"""Регистрация, вход (по логину или email) и выход для сайта и мобильного клиента.

Общая система авторизации проекта: роли user/admin, пароль хранится как хеш scrypt.
"""
from datetime import datetime, timezone
import re
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.database.db import get_lab_session
from app.database.models import AppUser, AuthToken
from app.services import mobile_auth

router = APIRouter(prefix="/api/mobile/auth", tags=["auth"])
LabDB = Annotated[Session, Depends(get_lab_session)]
# Только безопасные символы: <, >, кавычки и пробелы в адресе отклоняются (BUG10).
EMAIL = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$"
# Логин: 3–32 символа, латиница в нижнем регистре, цифры, точка, дефис, подчёркивание.
USERNAME = r"^[a-z0-9][a-z0-9._-]{2,31}$"
WRONG_LOGIN = "Неверный логин или пароль"


def lower_strip(value):
    return str(value).strip().lower() if value is not None else value


def check_password_strength(value: str) -> str:
    if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
        raise ValueError("Пароль должен содержать буквы и цифры")
    return value


def clean_name(value):
    value = " ".join(str(value or "").split())
    if not value:
        raise ValueError("Введите имя")
    return value


class Credentials(BaseModel):
    """Вход: login — логин или email. Поле email оставлено для старых клиентов."""
    model_config = ConfigDict(extra="forbid")
    login: Optional[str] = Field(default=None, min_length=3, max_length=254, examples=["alan"])
    email: Optional[str] = Field(default=None, min_length=3, max_length=254, examples=["student@academy.kz"])
    password: str = Field(min_length=8, max_length=128, examples=["Ielts2026"])

    _lower = field_validator("login", "email", mode="before")(classmethod(lambda cls, v: lower_strip(v)))

    @model_validator(mode="after")
    def one_identifier(self):
        identifier = self.login or self.email
        if not identifier:
            raise ValueError("Введите логин или email")
        if not (re.fullmatch(USERNAME, identifier) or re.fullmatch(EMAIL, identifier)):
            raise ValueError("Неверный формат логина или email")
        self.login = identifier
        return self


class Registration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Optional[str] = Field(default=None, pattern=USERNAME, examples=["aruzhan"])
    email: str = Field(min_length=5, max_length=254, pattern=EMAIL, examples=["student@academy.kz"])
    password: str = Field(min_length=8, max_length=128, examples=["Ielts2026"])
    name: str = Field(min_length=1, max_length=80, examples=["Аружан"])

    _lower = field_validator("username", "email", mode="before")(classmethod(lambda cls, v: lower_strip(v)))
    _name = field_validator("name", mode="before")(classmethod(lambda cls, v: clean_name(v)))
    _strong = field_validator("password")(classmethod(lambda cls, v: check_password_strength(v)))


class UserRead(BaseModel):
    id: int
    username: Optional[str] = None
    email: str
    name: str
    role: str = "user"


class TokenRead(BaseModel):
    access_token: str
    token_type: str
    expires_at: datetime
    user: UserRead


def free_username(session: Session, email: str) -> str:
    """Логин по умолчанию — часть email до «@» (только допустимые символы) + номер при совпадении."""
    base = re.sub(r"[^a-z0-9._-]", "", email.split("@")[0])[:28] or "user"
    base = base if re.fullmatch(USERNAME, base) else f"user{base}"[:28]
    candidate, number = base, 1
    while mobile_auth.find_by_username(session, candidate):
        number += 1
        candidate = f"{base}{number}"
    return candidate


@router.post("/register", response_model=TokenRead, status_code=status.HTTP_201_CREATED)
def register(payload: Registration, session: LabDB):
    if mobile_auth.find_user(session, payload.email):
        raise HTTPException(409, "Аккаунт с таким email уже существует. Войдите.")
    if payload.username and mobile_auth.find_by_username(session, payload.username):
        raise HTTPException(409, "Этот логин уже занят. Выберите другой.")
    username = payload.username or free_username(session, payload.email)
    # Хеширование scrypt занимает ~0,1–0,3 с: возвращаем соединение в пул до него (ЛР 8, оптимизация).
    session.rollback()
    # Роль при регистрации всегда «user»: администратора назначает только администратор.
    user = AppUser(username=username, email=payload.email, name=payload.name, role="user",
                   password_hash=mobile_auth.hash_password(payload.password), last_login_at=datetime.now(timezone.utc))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:  # одновременная регистрация того же адреса или логина
        session.rollback()
        raise HTTPException(409, "Аккаунт с таким email или логином уже существует. Войдите.") from exc
    session.refresh(user)
    mobile_auth.audit("register", user.email)
    return mobile_auth.issue_token(session, user)


@router.post("/login", response_model=TokenRead)
def login(payload: Credentials, session: LabDB):
    identifier = payload.login
    mobile_auth.check_rate_limit(identifier)
    user = mobile_auth.find_by_login(session, identifier)
    password_hash = user.password_hash if user else ""
    session.rollback()  # не держим соединение с БД во время проверки scrypt (ЛР 8, оптимизация)
    if user is None or not mobile_auth.verify_password(payload.password, password_hash):
        mobile_auth.register_failure(identifier)
        mobile_auth.audit("login_failed", identifier)
        # Одинаковый ответ: нельзя узнать, зарегистрирован ли логин.
        raise HTTPException(401, WRONG_LOGIN, headers={"WWW-Authenticate": "Bearer"})
    if not user.is_active:
        mobile_auth.audit("login_blocked", user.email)
        raise HTTPException(403, "Аккаунт заблокирован администратором")
    mobile_auth.clear_failures(identifier)
    mobile_auth.audit("login", user.email)
    user.last_login_at = datetime.now(timezone.utc)
    session.add(user)
    return mobile_auth.issue_token(session, user)


@router.get("/me", response_model=UserRead)
def me(user: Annotated[AppUser, Depends(mobile_auth.required_user)]):
    return mobile_auth.public_user(user)


@router.post("/logout")
def logout(request: Request, session: LabDB):
    token = mobile_auth.bearer_token(request)
    if token is None:
        raise HTTPException(401, "Войдите в аккаунт", headers={"WWW-Authenticate": "Bearer"})
    row = session.get(AuthToken, mobile_auth.token_digest(token))
    if row is not None:
        session.delete(row)
        session.commit()
    return {"signed_out": True}
