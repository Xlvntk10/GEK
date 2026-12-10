"""Учебные группы: CRUD, переход к следующему студенту в очереди и статистика группы."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import case, func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.database.models import AppUser, Defense, StudyGroup
from app.database.db import get_session
from app.routers.defenses import commission, get_group, make_current, now, save, to_read
from app.schemas import DefenseRead, GroupCreate, GroupRead, GroupUpdate
from app.services import auth, gek

router = APIRouter(prefix="/api/groups", tags=["groups"])
DB = Annotated[Session, Depends(get_session)]
Viewer = Annotated[AppUser, Depends(auth.required_user)]
Editor = Annotated[AppUser, Depends(auth.require_roles("admin", "secretary"))]
Queue = Annotated[AppUser, Depends(auth.require_roles("admin", "chair", "secretary"))]
Admin = Annotated[AppUser, Depends(auth.required_admin)]
DUPLICATE = "Группа с таким названием уже есть"


def group_read(session: Session, group: StudyGroup) -> GroupRead:
    total, completed = session.exec(select(
        func.count(Defense.id), func.coalesce(func.sum(case((col(Defense.final_grade).is_not(None), 1), else_=0)), 0))
        .where(Defense.group_id == group.id)).one()
    current = session.exec(select(Defense.id).where(Defense.group_id == group.id,
                                                    Defense.status == "current")).first()
    return GroupRead(**group.model_dump(), total=total, completed=completed, current_defense_id=current)


def name_taken(session: Session, name: str, exclude_id=None) -> bool:
    query = select(StudyGroup.id).where(func.lower(StudyGroup.name) == name.lower())
    if exclude_id is not None:
        query = query.where(StudyGroup.id != exclude_id)
    return session.exec(query).first() is not None


def commit_group(session: Session, group: StudyGroup) -> GroupRead:
    session.add(group)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE) from exc
    session.refresh(group)
    return group_read(session, group)


@router.get("", response_model=list[GroupRead])
def list_groups(session: DB, user: Viewer):
    return [group_read(session, group) for group in session.exec(select(StudyGroup).order_by(StudyGroup.name)).all()]


@router.get("/{group_id}", response_model=GroupRead)
def read_group(group_id: int, session: DB, user: Viewer):
    return group_read(session, get_group(session, group_id))


@router.post("", response_model=GroupRead, status_code=status.HTTP_201_CREATED)
def create_group(payload: GroupCreate, session: DB, user: Editor):
    if name_taken(session, payload.name):
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE)
    return commit_group(session, StudyGroup(**payload.model_dump()))


@router.patch("/{group_id}", response_model=GroupRead)
def update_group(group_id: int, payload: GroupUpdate, session: DB, user: Editor):
    group = get_group(session, group_id)
    changes = payload.model_dump(exclude_unset=True)
    if "name" in changes and name_taken(session, changes["name"], group.id):
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE)
    group.sqlmodel_update(changes)
    return commit_group(session, group)


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(group_id: int, session: DB, user: Admin):
    """Только администратор и только если в группе нет подтверждённых результатов."""
    group = get_group(session, group_id)
    if group_read(session, group).completed:
        raise HTTPException(status.HTTP_409_CONFLICT, "В группе есть подтверждённые результаты — удаление запрещено")
    session.delete(group)  # аттестации и оценки удаляются каскадом
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{group_id}/next", response_model=DefenseRead)
def next_student(group_id: int, session: DB, user: Queue):
    """«Пропустить и дальше»: незавершённый текущий становится пропущенным, вызывается следующий.

    Сначала ищется ближайший ожидающий после текущего (по кругу), затем — пропущенный.
    """
    get_group(session, group_id)
    queue = list(session.exec(select(Defense).where(Defense.group_id == group_id)
                              .order_by(Defense.order_no, Defense.id)).all())
    position = next((i for i, d in enumerate(queue) if d.status == "current"), -1)
    ordered = queue[position + 1:] + queue[:position + 1]
    candidates = [d for d in ordered if d.status != "current" and d.final_grade is None]
    target = next((d for d in candidates if d.status == "waiting"), None) or next(iter(candidates), None)
    if target is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "В очереди больше нет студентов")
    make_current(session, target)
    return save(session, target)


@router.get("/{group_id}/statistics")
def group_statistics(group_id: int, session: DB, user: Viewer):
    """Статистика группы: ход заседания, распределение оценок, качество и успеваемость."""
    group = get_group(session, group_id)
    members = commission(session)
    defenses = session.exec(select(Defense).where(Defense.group_id == group_id).order_by(Defense.order_no)).all()
    cards = [to_read(d, members, group.name).model_dump() for d in defenses]
    member_rows = [{"id": m.id, "position": m.position, "full_name": m.full_name} for m in members]
    return {"group": {"id": group.id, "name": group.name}, **gek.statistics(cards, member_rows),
            "ledger": [{key: card[key] for key in ("id", "order_no", "student_name", "assessment_name", "topic",
                                                    "average", "final_grade", "final_grade_name", "protocol_number",
                                                    "status")} for card in cards],
            "generated_at": now()}
