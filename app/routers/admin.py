"""Панель администратора: статистика и управление пользователями.

Все маршруты требуют Bearer-токен пользователя с ролью admin (иначе 401 / 403).
Защита от потери доступа: нельзя заблокировать, понизить или удалить себя и
последнего активного администратора.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import case, func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.database.db import get_lab_session
from app.database.models import AppUser, AuthToken, StudyWord
from app.routers.mobile_auth import EMAIL, USERNAME, check_password_strength, clean_name, lower_strip
from app.services import learning_stats, mobile_auth

router = APIRouter(prefix="/api/admin", tags=["admin"])
LabDB = Annotated[Session, Depends(get_lab_session)]
Admin = Annotated[AppUser, Depends(mobile_auth.required_admin)]
Role = Literal["user", "admin"]


class AdminUserRead(BaseModel):
    id: int
    username: Optional[str]
    email: str
    name: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime]
    words: int
    learned: int
    learned_percent: float


class AdminUserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(pattern=USERNAME)
    email: str = Field(min_length=5, max_length=254, pattern=EMAIL)
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    role: Role = "user"

    _lower = field_validator("username", "email", mode="before")(classmethod(lambda cls, v: lower_strip(v)))
    _name = field_validator("name", mode="before")(classmethod(lambda cls, v: clean_name(v)))
    _strong = field_validator("password")(classmethod(lambda cls, v: check_password_strength(v)))


class AdminUserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    role: Optional[Role] = None
    is_active: Optional[bool] = None

    _name = field_validator("name", mode="before")(classmethod(lambda cls, v: None if v is None else clean_name(v)))


def word_counts(session: Session) -> dict[int, tuple[int, int]]:
    rows = session.exec(select(StudyWord.owner_id, func.count(), func.sum(case((col(StudyWord.is_learned), 1), else_=0)))
                        .where(col(StudyWord.owner_id).is_not(None)).group_by(StudyWord.owner_id)).all()
    return {owner: (total, int(learned or 0)) for owner, total, learned in rows}


def to_read(user: AppUser, counts: dict[int, tuple[int, int]]) -> AdminUserRead:
    total, learned = counts.get(user.id, (0, 0))
    return AdminUserRead(**user.model_dump(exclude={"password_hash"}), words=total, learned=learned,
                         learned_percent=learning_stats.percent(learned, total) or 0.0)


def get_user(session: Session, user_id: int) -> AppUser:
    user = session.get(AppUser, user_id)
    if user is None:
        raise HTTPException(404, f"Пользователь с id={user_id} не найден")
    return user


def other_active_admins(session: Session, user_id: int) -> int:
    return session.exec(select(func.count()).select_from(AppUser).where(
        AppUser.role == "admin", AppUser.is_active == True, AppUser.id != user_id)).one()  # noqa: E712


@router.get("/stats")
def stats(session: LabDB, admin: Admin):
    """Сводная статистика системы — все числа считаются запросами к базе в момент вызова."""
    now = datetime.now(timezone.utc)
    users = session.exec(select(AppUser)).all()
    own_words = session.exec(select(StudyWord).where(col(StudyWord.owner_id).is_not(None))).all()
    sessions = session.exec(select(func.count()).select_from(AuthToken).where(AuthToken.expires_at > now)).one()
    week_ago = now - timedelta(days=7)
    created = Counter(mobile_auth.as_utc(u.created_at).date() for u in users)
    today = now.date()
    counts = word_counts(session)
    top = sorted((to_read(u, counts) for u in users), key=lambda u: (-u.words, u.id))[:5]
    active_users = sum(1 for u in users if u.last_login_at and mobile_auth.as_utc(u.last_login_at) >= week_ago)
    return dict(
        users=dict(total=len(users), admins=sum(u.role == "admin" for u in users),
                   regular=sum(u.role == "user" for u in users),
                   active=sum(u.is_active for u in users), blocked=sum(not u.is_active for u in users),
                   new_last_7_days=sum(mobile_auth.as_utc(u.created_at) >= week_ago for u in users),
                   logged_in_last_7_days=active_users,
                   activity_percent=learning_stats.percent(active_users, len(users)) or 0.0),
        sessions=dict(active=sessions),
        words=dict(**learning_stats.word_stats(own_words),
                   per_user=round(len(own_words) / len(users), 1) if users else 0.0),
        registrations=[dict(date=(today - timedelta(days=i)).isoformat(), count=created[today - timedelta(days=i)])
                       for i in reversed(range(14))],
        top_users=[u.model_dump(include={"id", "username", "name", "words", "learned", "learned_percent"}) for u in top],
        generated_at=now,
    )


@router.get("/users", response_model=list[AdminUserRead])
def list_users(session: LabDB, admin: Admin,
               search: Annotated[Optional[str], Query(max_length=80)] = None,
               role: Optional[Role] = None, is_active: Optional[bool] = None):
    query = select(AppUser)
    if search and search.strip():
        needle = search.strip().lower()
        query = query.where(func.lower(AppUser.email).contains(needle, autoescape=True)
                            | func.lower(func.coalesce(AppUser.username, "")).contains(needle, autoescape=True)
                            | func.lower(AppUser.name).contains(needle, autoescape=True))
    if role:
        query = query.where(AppUser.role == role)
    if is_active is not None:
        query = query.where(AppUser.is_active == is_active)
    counts = word_counts(session)
    return [to_read(u, counts) for u in session.exec(query.order_by(AppUser.id)).all()]


@router.post("/users", response_model=AdminUserRead, status_code=status.HTTP_201_CREATED)
def create_user(payload: AdminUserCreate, session: LabDB, admin: Admin):
    if mobile_auth.find_by_username(session, payload.username) or mobile_auth.find_user(session, payload.email):
        raise HTTPException(409, "Пользователь с таким логином или email уже существует")
    session.rollback()
    user = AppUser(username=payload.username, email=payload.email, name=payload.name, role=payload.role,
                   password_hash=mobile_auth.hash_password(payload.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "Пользователь с таким логином или email уже существует") from exc
    session.refresh(user)
    mobile_auth.audit("admin_create_user", user.email)
    return to_read(user, {})


@router.patch("/users/{user_id}", response_model=AdminUserRead)
def update_user(user_id: int, payload: AdminUserUpdate, session: LabDB, admin: Admin):
    user = get_user(session, user_id)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    losing_admin = (changes.get("role") == "user" or changes.get("is_active") is False) and user.role == "admin"
    if user.id == admin.id and (changes.get("role") == "user" or changes.get("is_active") is False):
        raise HTTPException(409, "Нельзя снять роль администратора или заблокировать самого себя")
    if losing_admin and other_active_admins(session, user.id) == 0:
        raise HTTPException(409, "В системе должен остаться хотя бы один активный администратор")
    user.sqlmodel_update(changes)
    if changes.get("is_active") is False:
        mobile_auth.revoke_tokens(session, user.id)  # блокировка сразу завершает все сессии
    session.add(user)
    session.commit()
    session.refresh(user)
    mobile_auth.audit("admin_update_user", user.email)
    return to_read(user, word_counts(session))


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, session: LabDB, admin: Admin):
    user = get_user(session, user_id)
    if user.id == admin.id:
        raise HTTPException(409, "Нельзя удалить собственный аккаунт администратора")
    mobile_auth.audit("admin_delete_user", user.email)
    session.delete(user)  # слова и токены удаляются каскадом
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
