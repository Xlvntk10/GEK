"""CRUD «Личный словарь IELTS»: GET (поиск, фильтры, сортировка), POST, PATCH, DELETE.

Гость (без заголовка Authorization) работает с общим демо-словарём (owner_id = NULL).
Пользователь мобильного приложения с Bearer-токеном видит только свои слова.
Все условия собираются через select().where() с параметрами — без конкатенации SQL.
"""
from datetime import datetime, timezone
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, true
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.database.db import get_lab_session
from app.database.models import AppUser, StudyWord
from app.services import learning_stats
from app.services.mobile_auth import optional_user
from app.word_schemas import DeleteResult, Level, Skill, WordCreate, WordRead, WordUpdate

router = APIRouter(prefix="/api/words", tags=["words"])
LabDB = Annotated[Session, Depends(get_lab_session)]
User = Annotated[Optional[AppUser], Depends(optional_user)]
SORT_COLUMNS = {
    "created_at": StudyWord.created_at,
    "updated_at": StudyWord.updated_at,
    "term": StudyWord.term,
    "difficulty": StudyWord.difficulty,
    "level": StudyWord.level,
}


def owner_filter_id(owner_id: Optional[int]):
    return col(StudyWord.owner_id).is_(None) if owner_id is None else StudyWord.owner_id == owner_id


def owner_filter(user: Optional[AppUser]):
    return owner_filter_id(user.id if user else None)


def get_word(session: Session, word_id: int, user: Optional[AppUser]) -> StudyWord:
    """Сначала ищем запись: чужое или несуществующее слово — одинаково 404."""
    word = session.get(StudyWord, word_id)
    if word is None or word.owner_id != (user.id if user else None):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Слово с id={word_id} не найдено")
    return word


def save(session: Session, word: StudyWord) -> StudyWord:
    # UNIQUE(owner_id, term) не срабатывает для NULL, поэтому проверяем явно и без учёта регистра.
    duplicate = session.exec(select(StudyWord.id).where(
        owner_filter_id(word.owner_id), func.lower(StudyWord.term) == word.term.lower(),
        StudyWord.id != word.id if word.id is not None else true())).first()
    if duplicate is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Такое слово уже есть в словаре")
    session.add(word)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Такое слово уже есть в словаре") from exc
    session.refresh(word)
    return word


@router.get("", response_model=list[WordRead])
def list_words(
    session: LabDB,
    user: User,
    response: Response,
    search: Annotated[Optional[str], Query(max_length=80, description="Часть слова, перевода или примера")] = None,
    skill: Optional[Skill] = None,
    level: Optional[Level] = None,
    is_learned: Optional[bool] = None,
    min_difficulty: Annotated[Optional[int], Query(ge=1, le=5)] = None,
    max_difficulty: Annotated[Optional[int], Query(ge=1, le=5)] = None,
    sort_by: Literal["created_at", "updated_at", "term", "difficulty", "level"] = "created_at",
    order: Literal["asc", "desc"] = "desc",
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    if min_difficulty is not None and max_difficulty is not None and min_difficulty > max_difficulty:
        raise HTTPException(422, "min_difficulty не может быть больше max_difficulty")
    conditions = [owner_filter(user)]
    if search and search.strip():
        needle = search.strip().lower()
        conditions.append(
            func.lower(StudyWord.term).contains(needle, autoescape=True)
            | func.lower(StudyWord.translation).contains(needle, autoescape=True)
            | func.lower(StudyWord.example).contains(needle, autoescape=True)
        )
    if skill:
        conditions.append(StudyWord.skill == skill)
    if level:
        conditions.append(StudyWord.level == level)
    if is_learned is not None:
        conditions.append(StudyWord.is_learned == is_learned)
    if min_difficulty is not None:
        conditions.append(StudyWord.difficulty >= min_difficulty)
    if max_difficulty is not None:
        conditions.append(StudyWord.difficulty <= max_difficulty)
    total = session.exec(select(func.count()).select_from(StudyWord).where(*conditions)).one()
    column = SORT_COLUMNS[sort_by]
    ordering = column.asc() if order == "asc" else column.desc()
    query = select(StudyWord).where(*conditions).order_by(ordering, StudyWord.id).offset(offset).limit(limit)
    response.headers["X-Total-Count"] = str(total)
    return session.exec(query).all()


@router.get("/stats")
def words_stats(session: LabDB, user: User):
    """Прогресс по словарю, вычисленный из базы: изучено, осталось, процент, по навыкам и уровням."""
    return learning_stats.word_stats(session.exec(select(StudyWord).where(owner_filter(user))).all())


@router.get("/{word_id}", response_model=WordRead)
def read_word(word_id: int, session: LabDB, user: User):
    return get_word(session, word_id, user)


@router.post("", response_model=WordRead, status_code=status.HTTP_201_CREATED)
def create_word(payload: WordCreate, session: LabDB, user: User):
    word = StudyWord(**payload.model_dump(), owner_id=user.id if user else None)
    return save(session, word)


@router.patch("/{word_id}", response_model=WordRead)
def update_word(word_id: int, payload: WordUpdate, session: LabDB, user: User):
    word = get_word(session, word_id, user)
    word.sqlmodel_update(payload.model_dump(exclude_unset=True))
    word.updated_at = datetime.now(timezone.utc)
    return save(session, word)


@router.delete("/{word_id}", response_model=DeleteResult)
def delete_word(word_id: int, session: LabDB, user: User):
    word = get_word(session, word_id, user)
    session.delete(word)
    session.commit()
    return DeleteResult(id=word_id, message=f"Слово «{word.term}» удалено")
