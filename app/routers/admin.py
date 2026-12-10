"""Панель администратора: сводная статистика и управление аккаунтами.

Все маршруты требуют Bearer-токен пользователя с ролью admin (иначе 401 / 403).
Защита от потери доступа: нельзя заблокировать, понизить или удалить себя и
последнего активного администратора. Председатель привязывается к месту 0 в составе
ГЭК, член комиссии — к местам 1–4; у одного места не больше одного аккаунта.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.database.db import get_session
from app.database.models import AppUser, AuthToken, CommissionMember, Defense, Score, StudyGroup
from app.routers.auth import EMAIL, USERNAME, check_password_strength, clean_name, lower_strip
from app.services import auth, gek

router = APIRouter(prefix="/api/admin", tags=["admin"])
DB = Annotated[Session, Depends(get_session)]
Admin = Annotated[AppUser, Depends(auth.required_admin)]
Role = Literal["admin", "chair", "secretary", "member"]
TAKEN = "Пользователь с таким логином или email уже существует"


class AdminUserRead(BaseModel):
    id: int
    username: str
    email: str
    name: str
    role: str
    role_name: str
    member_id: Optional[int]
    member_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime]
    scores_given: int = 0


class AdminUserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(pattern=USERNAME)
    email: str = Field(min_length=5, max_length=254, pattern=EMAIL)
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    role: Role = "member"
    member_id: Optional[int] = Field(default=None, gt=0)

    _lower = field_validator("username", "email", mode="before")(classmethod(lambda cls, v: lower_strip(v)))
    _name = field_validator("name", mode="before")(classmethod(lambda cls, v: clean_name(v)))
    _strong = field_validator("password")(classmethod(lambda cls, v: check_password_strength(v)))


class AdminUserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    role: Optional[Role] = None
    member_id: Optional[int] = Field(default=None, gt=0)
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)

    _name = field_validator("name", mode="before")(classmethod(lambda cls, v: None if v is None else clean_name(v)))
    _strong = field_validator("password")(classmethod(lambda cls, v: None if v is None else check_password_strength(v)))


def score_counts(session: Session) -> dict[int, int]:
    rows = session.exec(select(Score.updated_by_id, func.count()).where(Score.updated_by_id.is_not(None))
                        .group_by(Score.updated_by_id)).all()
    return dict(rows)


def to_read(session: Session, user: AppUser, counts: dict[int, int]) -> AdminUserRead:
    member = session.get(CommissionMember, user.member_id) if user.member_id else None
    return AdminUserRead(**user.model_dump(exclude={"password_hash"}), role_name=auth.ROLE_NAMES[user.role],
                         member_name=member.full_name if member else None, scores_given=counts.get(user.id, 0))


def get_user(session: Session, user_id: int) -> AppUser:
    user = session.get(AppUser, user_id)
    if user is None:
        raise HTTPException(404, f"Пользователь с id={user_id} не найден")
    return user


def other_active_admins(session: Session, user_id: int) -> int:
    return session.exec(select(func.count()).select_from(AppUser).where(
        AppUser.role == "admin", AppUser.is_active == True, AppUser.id != user_id)).one()  # noqa: E712


def check_binding(session: Session, role: str, member_id: Optional[int], user_id: Optional[int]) -> Optional[int]:
    """Председатель — место 0, член комиссии — места 1–4 (или пока без привязки). Остальным привязка не нужна."""
    if role not in ("chair", "member"):
        return None
    if member_id is None:
        if role == "chair":
            raise HTTPException(422, "Укажите member_id председателя ГЭК")
        return None
    member = session.get(CommissionMember, member_id)
    if member is None:
        raise HTTPException(404, f"Член комиссии с id={member_id} не найден")
    if (role == "chair") != (member.position == 0):
        raise HTTPException(422, "Председатель привязывается к первой строке комиссии, член — к строкам 2–5")
    owner = session.exec(select(AppUser.id).where(AppUser.member_id == member_id)).first()
    if owner is not None and owner != user_id:
        raise HTTPException(409, "У этого члена комиссии уже есть аккаунт")
    return member_id


@router.get("/stats")
def stats(session: DB, admin: Admin):
    """Сводная статистика системы — все числа считаются запросами к базе в момент вызова."""
    now = datetime.now(timezone.utc)
    users = session.exec(select(AppUser)).all()
    sessions = session.exec(select(func.count()).select_from(AuthToken).where(AuthToken.expires_at > now)).one()
    week_ago = now - timedelta(days=7)
    roles = Counter(u.role for u in users)
    defenses = session.exec(select(Defense.status, Defense.final_grade, Defense.protocol_number)).all()
    grades = Counter(grade for _, grade, _ in defenses if grade is not None)
    done = sum(grades.values())
    active_users = sum(1 for u in users if u.last_login_at and auth.as_utc(u.last_login_at) >= week_ago)
    unbound = sum(1 for u in users if u.role in ("chair", "member") and u.member_id is None)
    return dict(
        users=dict(total=len(users), by_role={role: roles[role] for role in auth.ROLE_NAMES},
                   active=sum(u.is_active for u in users), blocked=sum(not u.is_active for u in users),
                   unbound_members=unbound, logged_in_last_7_days=active_users,
                   activity_percent=gek.percent(active_users, len(users)) or 0.0),
        sessions=dict(active=sessions),
        defenses=dict(groups=session.exec(select(func.count()).select_from(StudyGroup)).one(),
                      total=len(defenses), completed=done,
                      progress_percent=gek.percent(done, len(defenses)) or 0.0,
                      protocols=sum(1 for *_, number in defenses if number is not None),
                      grades={str(g): grades[g] for g in (5, 4, 3, 2)},
                      quality_percent=gek.percent(grades[5] + grades[4], done)),
        generated_at=now,
    )


@router.get("/users", response_model=list[AdminUserRead])
def list_users(session: DB, admin: Admin,
               search: Annotated[Optional[str], Query(max_length=80)] = None,
               role: Optional[Role] = None, is_active: Optional[bool] = None):
    query = select(AppUser)
    if search and search.strip():
        needle = search.strip().lower()
        query = query.where(func.lower(AppUser.email).contains(needle, autoescape=True)
                            | func.lower(AppUser.username).contains(needle, autoescape=True)
                            | func.lower(AppUser.name).contains(needle, autoescape=True))
    if role:
        query = query.where(AppUser.role == role)
    if is_active is not None:
        query = query.where(AppUser.is_active == is_active)
    counts = score_counts(session)
    return [to_read(session, u, counts) for u in session.exec(query.order_by(AppUser.id)).all()]


@router.post("/users", response_model=AdminUserRead, status_code=status.HTTP_201_CREATED)
def create_user(payload: AdminUserCreate, session: DB, admin: Admin):
    if auth.find_by_username(session, payload.username) or auth.find_user(session, payload.email):
        raise HTTPException(409, TAKEN)
    member_id = check_binding(session, payload.role, payload.member_id, None)
    session.rollback()  # не держим соединение во время хеширования scrypt
    user = AppUser(username=payload.username, email=payload.email, name=payload.name, role=payload.role,
                   member_id=member_id, password_hash=auth.hash_password(payload.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, TAKEN + " или член комиссии уже занят") from exc
    session.refresh(user)
    auth.audit("admin_create_user", user.email)
    return to_read(session, user, {})


@router.patch("/users/{user_id}", response_model=AdminUserRead)
def update_user(user_id: int, payload: AdminUserUpdate, session: DB, admin: Admin):
    user = get_user(session, user_id)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    old_role = user.role
    new_role = changes.get("role", old_role)
    demoting = user.role == "admin" and (new_role != "admin" or changes.get("is_active") is False)
    if user.id == admin.id and demoting:
        raise HTTPException(409, "Нельзя снять роль администратора или заблокировать самого себя")
    if demoting and other_active_admins(session, user.id) == 0:
        raise HTTPException(409, "В системе должен остаться хотя бы один активный администратор")
    member_id = changes.pop("member_id", user.member_id if new_role == old_role else None)
    user.member_id = check_binding(session, new_role, member_id, user.id)
    password = changes.pop("password", None)
    user.sqlmodel_update(changes)
    if password:
        user.password_hash = auth.hash_password(password)
    if changes.get("is_active") is False or password or new_role != old_role:
        auth.revoke_tokens(session, user.id)  # блокировка и смена пароля сразу завершают все сессии
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "У этого члена комиссии уже есть аккаунт") from exc
    session.refresh(user)
    auth.audit("admin_update_user", user.email)
    return to_read(session, user, score_counts(session))


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, session: DB, admin: Admin):
    user = get_user(session, user_id)
    if user.id == admin.id:
        raise HTTPException(409, "Нельзя удалить собственный аккаунт администратора")
    if user.role == "admin" and user.is_active and other_active_admins(session, user.id) == 0:
        raise HTTPException(409, "Нельзя удалить последнего администратора")
    auth.audit("admin_delete_user", user.email)
    session.delete(user)  # токены удаляются каскадом, в оценках автор становится NULL
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
