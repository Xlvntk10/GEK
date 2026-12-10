"""Аттестации (защиты): CRUD, очередь, оценки, подтверждение итога, протокол.

Матрица прав (проверяется на сервере в каждом запросе):

| Действие                               | admin | chair | secretary | member |
|----------------------------------------|:-----:|:-----:|:---------:|:------:|
| Просмотр списка, карточки, протокола   |   +   |   +   |     +     |   +    |
| Добавить / изменить / удалить запись   |   +   |   –   |     +     |   –    |
| Изменить завершённую аттестацию        |   +   |   –   |     –     |   –    |
| Выставить оценку                       | любую | свою  |     –     | свою   |
| Подтвердить итоговую оценку            |   +   |   +   |     –     |   –    |
| Очередь: следующий / вызвать           |   +   |   +   |     +     |   –    |
| Сформировать официальный протокол      |   +   |   +   |     +     |   –    |
| Вернуть на пересмотр (снять итог)      |   +   |   –   |     –     |   –    |

Все условия собираются через select().where() с параметрами — без конкатенации SQL.
"""
from datetime import datetime, timezone
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.database.db import get_session
from app.database.models import AppUser, CommissionMember, Defense, GekSettings, Score, StudyGroup
from app.schemas import (AssessmentType, ConfirmInput, DefenseCreate, DefenseRead, DefenseUpdate, ScoreInput,
                         ScoreRead, Status)
from app.services import auth, gek

router = APIRouter(prefix="/api/defenses", tags=["defenses"])
DB = Annotated[Session, Depends(get_session)]
Viewer = Annotated[AppUser, Depends(auth.required_user)]
Editor = Annotated[AppUser, Depends(auth.require_roles("admin", "secretary"))]
Scorer = Annotated[AppUser, Depends(auth.require_roles("admin", "chair", "member"))]
Chair = Annotated[AppUser, Depends(auth.require_roles("admin", "chair"))]
Queue = Annotated[AppUser, Depends(auth.require_roles("admin", "chair", "secretary"))]
Admin = Annotated[AppUser, Depends(auth.required_admin)]


def now():
    return datetime.now(timezone.utc)


def commission(session: Session) -> list[CommissionMember]:
    return list(session.exec(select(CommissionMember).order_by(CommissionMember.position)).all())


def to_read(defense: Defense, members: list[CommissionMember], group_name: Optional[str] = None) -> DefenseRead:
    """Карточка аттестации с вычисленными полями: средний балл, рекомендуемая оценка, полнота."""
    by_member = {score.member_id: score.value for score in defense.scores}
    rows = [ScoreRead(member_id=m.id, position=m.position, member_name=m.full_name, title=m.title,
                      value=by_member.get(m.id)) for m in members]
    avg = gek.average(row.value for row in rows)
    suggested = gek.suggested_grade(avg)
    return DefenseRead(
        **defense.model_dump(exclude={"confirmed_by_id"}),
        group_name=group_name or (defense.group.name if defense.group else ""),
        assessment_name=gek.TYPE_NAMES[defense.assessment_type], status_name=gek.STATUS_NAMES[defense.status],
        scores=rows, scored=sum(row.value is not None for row in rows), members_total=len(members),
        average=avg, suggested_grade=suggested, suggested_grade_name=gek.grade_name(suggested),
        final_grade_name=gek.grade_name(defense.final_grade))


def get_defense(session: Session, defense_id: int) -> Defense:
    defense = session.get(Defense, defense_id)
    if defense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Аттестация с id={defense_id} не найдена")
    return defense


def get_group(session: Session, group_id: int) -> StudyGroup:
    group = session.get(StudyGroup, group_id)
    if group is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Группа с id={group_id} не найдена")
    return group


def save(session: Session, defense: Defense) -> DefenseRead:
    defense.updated_at = now()
    session.add(defense)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "У этого студента в группе уже есть аттестация такого вида") from exc
    session.refresh(defense)
    return to_read(defense, commission(session))


def duplicate_exists(session: Session, defense: Defense) -> bool:
    query = select(Defense.id).where(Defense.group_id == defense.group_id,
                                     func.lower(Defense.student_name) == defense.student_name.lower(),
                                     Defense.assessment_type == defense.assessment_type)
    if defense.id is not None:
        query = query.where(Defense.id != defense.id)
    return session.exec(query).first() is not None


def check_project_fields(defense: Defense):
    if defense.assessment_type == "project" and (len(defense.supervisor) < 3 or len(defense.reviewer) < 3):
        raise HTTPException(422, "Для дипломного проекта укажите руководителя и рецензента (от 3 символов)")


SORT_COLUMNS = {"order_no": Defense.order_no, "student_name": Defense.student_name,
                "created_at": Defense.created_at, "updated_at": Defense.updated_at,
                "final_grade": Defense.final_grade}


@router.get("", response_model=list[DefenseRead])
def list_defenses(
    session: DB, user: Viewer, response: Response,
    group_id: Annotated[Optional[int], Query(gt=0)] = None,
    search: Annotated[Optional[str], Query(max_length=80, description="ФИО, тема/дисциплина, руководитель")] = None,
    status_filter: Annotated[Optional[Status], Query(alias="status")] = None,
    assessment_type: Optional[AssessmentType] = None,
    confirmed: Optional[bool] = None,
    has_protocol: Optional[bool] = None,
    min_average: Annotated[Optional[float], Query(ge=2, le=5)] = None,
    max_average: Annotated[Optional[float], Query(ge=2, le=5)] = None,
    sort_by: Literal["order_no", "student_name", "created_at", "updated_at", "final_grade", "average"] = "order_no",
    order: Literal["asc", "desc"] = "asc",
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Очередь аттестаций с поиском, фильтрами, сортировкой и пагинацией (заголовок X-Total-Count)."""
    if min_average is not None and max_average is not None and min_average > max_average:
        raise HTTPException(422, "min_average не может быть больше max_average")
    averages = (select(Score.defense_id, func.avg(Score.value).label("avg"))
                .group_by(Score.defense_id).subquery())
    conditions = []
    if group_id is not None:
        conditions.append(Defense.group_id == group_id)
    if search and search.strip():
        needle = search.strip().lower()
        conditions.append(func.lower(Defense.student_name).contains(needle, autoescape=True)
                          | func.lower(Defense.topic).contains(needle, autoescape=True)
                          | func.lower(Defense.supervisor).contains(needle, autoescape=True)
                          | func.lower(Defense.reviewer).contains(needle, autoescape=True))
    if status_filter:
        conditions.append(Defense.status == status_filter)
    if assessment_type:
        conditions.append(Defense.assessment_type == assessment_type)
    if confirmed is not None:
        conditions.append(col(Defense.final_grade).is_not(None) if confirmed else col(Defense.final_grade).is_(None))
    if has_protocol is not None:
        conditions.append(col(Defense.protocol_number).is_not(None) if has_protocol
                          else col(Defense.protocol_number).is_(None))
    if min_average is not None:
        conditions.append(averages.c.avg >= min_average)
    if max_average is not None:
        conditions.append(averages.c.avg <= max_average)
    base = select(Defense).outerjoin(averages, averages.c.defense_id == Defense.id).where(*conditions)
    total = session.exec(select(func.count()).select_from(base.subquery())).one()
    column = averages.c.avg if sort_by == "average" else SORT_COLUMNS[sort_by]
    ordering = column.asc() if order == "asc" else column.desc()
    rows = session.exec(base.order_by(ordering.nulls_last(), Defense.order_no, Defense.id)
                        .offset(offset).limit(limit)).all()
    response.headers["X-Total-Count"] = str(total)
    members = commission(session)
    return [to_read(defense, members) for defense in rows]


@router.get("/{defense_id}", response_model=DefenseRead)
def read_defense(defense_id: int, session: DB, user: Viewer):
    return to_read(get_defense(session, defense_id), commission(session))


@router.post("", response_model=DefenseRead, status_code=status.HTTP_201_CREATED)
def create_defense(payload: DefenseCreate, session: DB, user: Editor):
    get_group(session, payload.group_id)
    last = session.exec(select(func.max(Defense.order_no)).where(Defense.group_id == payload.group_id)).one()
    has_current = session.exec(select(Defense.id).where(Defense.group_id == payload.group_id,
                                                        Defense.status == "current")).first()
    defense = Defense(**payload.model_dump(), order_no=(last or 0) + 1,
                      status="waiting" if has_current or last else "current")
    if duplicate_exists(session, defense):
        raise HTTPException(status.HTTP_409_CONFLICT, "У этого студента в группе уже есть аттестация такого вида")
    return save(session, defense)


@router.patch("/{defense_id}", response_model=DefenseRead)
def update_defense(defense_id: int, payload: DefenseUpdate, session: DB, user: Editor):
    defense = get_defense(session, defense_id)
    if defense.status == "done" and user.role != "admin":
        raise HTTPException(status.HTTP_409_CONFLICT, "Завершённую аттестацию может исправить только администратор")
    defense.sqlmodel_update(payload.model_dump(exclude_unset=True))
    check_project_fields(defense)
    if duplicate_exists(session, defense):
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "У этого студента в группе уже есть аттестация такого вида")
    return save(session, defense)


@router.delete("/{defense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_defense(defense_id: int, session: DB, user: Editor):
    defense = get_defense(session, defense_id)
    if defense.final_grade is not None:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "Аттестация с подтверждённым итогом не удаляется: результат уже зафиксирован")
    session.delete(defense)  # оценки удаляются каскадом
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Оценивание -------------------------------------------------------------------

@router.put("/{defense_id}/score", response_model=DefenseRead)
def put_score(defense_id: int, payload: ScoreInput, session: DB, user: Scorer):
    """Выставить или изменить оценку. Член комиссии и председатель — только в своей строке."""
    defense = get_defense(session, defense_id)
    if defense.status not in gek.SCORABLE or defense.final_grade is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Оценивать можно только текущую или пропущенную защиту")
    if user.role == "admin":
        member_id = payload.member_id or user.member_id
        if member_id is None:
            raise HTTPException(422, "Администратор указывает member_id — чью оценку он исправляет")
    else:
        if user.member_id is None:
            raise HTTPException(403, "Аккаунт ещё не связан с членом комиссии. Обратитесь к администратору.")
        if payload.member_id is not None and payload.member_id != user.member_id:
            raise HTTPException(403, "Можно изменять только собственную оценку")
        member_id = user.member_id
    if session.get(CommissionMember, member_id) is None:
        raise HTTPException(404, f"Член комиссии с id={member_id} не найден")
    score = session.exec(select(Score).where(Score.defense_id == defense.id, Score.member_id == member_id)).first()
    if score is None:
        score = Score(defense_id=defense.id, member_id=member_id, value=payload.value)
    score.value, score.updated_by_id, score.updated_at = payload.value, user.id, now()
    session.add(score)
    return save(session, defense)


@router.post("/{defense_id}/confirm", response_model=DefenseRead)
def confirm(defense_id: int, payload: ConfirmInput, session: DB, user: Chair):
    """Председатель фиксирует итог по решению комиссии после получения всех оценок."""
    defense = get_defense(session, defense_id)
    if defense.final_grade is not None or defense.status not in gek.SCORABLE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Подтвердить можно только текущую или пропущенную защиту")
    members = commission(session)
    if len(defense.scores) < len(members):
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Выставлены не все оценки: {len(defense.scores)} из {len(members)}")
    defense.final_grade, defense.status = payload.final_grade, "done"
    defense.confirmed_at, defense.confirmed_by_id = now(), user.id
    return save(session, defense)


@router.post("/{defense_id}/reopen", response_model=DefenseRead)
def reopen(defense_id: int, session: DB, user: Admin):
    """Только администратор: снять итог (например, после технической ошибки). Протокол аннулируется."""
    defense = get_defense(session, defense_id)
    if defense.final_grade is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Итог ещё не подтверждён")
    defense.final_grade = defense.confirmed_at = defense.confirmed_by_id = None
    defense.protocol_number = defense.protocol_at = None
    defense.status = "skipped"
    return save(session, defense)


@router.post("/{defense_id}/call", response_model=DefenseRead)
def call(defense_id: int, session: DB, user: Queue):
    """Вызвать студента к защите вне очереди: он становится текущим, прежний текущий — пропущенным."""
    defense = get_defense(session, defense_id)
    if defense.final_grade is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Эта аттестация уже завершена")
    make_current(session, defense)
    return save(session, defense)


def make_current(session: Session, defense: Defense):
    for other in session.exec(select(Defense).where(Defense.group_id == defense.group_id,
                                                    Defense.status == "current", Defense.id != defense.id)).all():
        other.status, other.updated_at = "skipped", now()
        session.add(other)
    defense.status = "current"


# --- Протокол ---------------------------------------------------------------------

@router.post("/{defense_id}/protocol", response_model=DefenseRead)
def issue_protocol(defense_id: int, session: DB, user: Queue):
    """Присвоить номер официальному протоколу. До подтверждения итога доступен только черновик."""
    defense = get_defense(session, defense_id)
    if defense.final_grade is None:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "Официальный протокол формируется только после подтверждения решения")
    if defense.protocol_number is None:
        last = session.exec(select(func.max(Defense.protocol_number))).one()
        defense.protocol_number, defense.protocol_at = (last or 0) + 1, now()
    return save(session, defense)


@router.get("/{defense_id}/protocol")
def protocol(defense_id: int, session: DB, user: Viewer):
    """Данные протокола для печати: реквизиты, оценки, средний балл, решение и строки подписей."""
    defense = get_defense(session, defense_id)
    settings = session.get(GekSettings, 1) or GekSettings()
    card = to_read(defense, commission(session))
    official = defense.protocol_number is not None
    return {
        "draft": not official,
        "number": defense.protocol_number,
        "issued_at": defense.protocol_at,
        "session_date": settings.session_date,
        "commission_title": settings.commission_title,
        "group": card.group_name,
        "student": defense.student_name,
        "assessment_type": defense.assessment_type,
        "assessment_name": card.assessment_name,
        "topic_label": "Дисциплина" if defense.assessment_type == "exam" else "Тема дипломного проекта",
        "topic": defense.topic,
        "supervisor": defense.supervisor or None,
        "reviewer": defense.reviewer or None,
        "scores": [row.model_dump() for row in card.scores],
        "average": card.average,
        "final_grade": defense.final_grade,
        "final_grade_name": card.final_grade_name,
        "final_grade_name_kz": gek.GRADE_NAMES_KZ.get(defense.final_grade) if defense.final_grade else None,
        "decision": gek.decision_text(defense.assessment_type, defense.final_grade, defense.student_name)
        if defense.final_grade else None,
        "signatures": [{"role": row.title, "name": row.member_name} for row in card.scores]
        + [{"role": "Секретарь", "name": settings.secretary_name}],
    }
