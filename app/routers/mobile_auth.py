"""Регистрация, вход и выход мобильного клиента по email и паролю (ЛР 10)."""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.database.db import get_lab_session
from app.database.models import AppUser, AuthToken
from app.services import mobile_auth

router = APIRouter(prefix="/api/mobile/auth", tags=["mobile-auth"])
LabDB = Annotated[Session, Depends(get_lab_session)]
EMAIL = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=5, max_length=254, pattern=EMAIL, examples=["student@academy.kz"])
    password: str = Field(min_length=8, max_length=128, examples=["Ielts2026!"])

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return str(value).strip().lower() if value is not None else value


class Registration(Credentials):
    name: str = Field(min_length=1, max_length=40, examples=["Аружан"])

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):
        value = " ".join(str(value or "").split())
        if not value:
            raise ValueError("Введите имя")
        return value

    @field_validator("password")
    @classmethod
    def strong_password(cls, value):
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Пароль должен содержать буквы и цифры")
        return value


class UserRead(BaseModel):
    id: int
    email: str
    name: str


class TokenRead(BaseModel):
    access_token: str
    token_type: str
    expires_at: datetime
    user: UserRead


@router.post("/register", response_model=TokenRead, status_code=status.HTTP_201_CREATED)
def register(payload: Registration, session: LabDB):
    if mobile_auth.find_user(session, payload.email):
        raise HTTPException(409, "Аккаунт с таким email уже существует. Войдите.")
    user = AppUser(email=payload.email, name=payload.name, password_hash=mobile_auth.hash_password(payload.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:  # одновременная регистрация того же адреса
        session.rollback()
        raise HTTPException(409, "Аккаунт с таким email уже существует. Войдите.") from exc
    session.refresh(user)
    return mobile_auth.issue_token(session, user)


@router.post("/login", response_model=TokenRead)
def login(payload: Credentials, session: LabDB):
    mobile_auth.check_rate_limit(payload.email)
    user = mobile_auth.find_user(session, payload.email)
    if user is None or not mobile_auth.verify_password(payload.password, user.password_hash):
        mobile_auth.register_failure(payload.email)
        # Одинаковый ответ: нельзя узнать, зарегистрирован ли адрес.
        raise HTTPException(401, "Неверный email или пароль", headers={"WWW-Authenticate": "Bearer"})
    mobile_auth.clear_failures(payload.email)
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
