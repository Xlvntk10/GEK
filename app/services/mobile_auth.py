"""Вход по email и паролю для мобильного клиента (ЛР 10).

* Пароль хранится только как хеш scrypt с уникальной солью.
* Токен доступа — случайная строка; в базе лежит лишь её SHA-256.
* Выход удаляет токен на сервере, поэтому украденный старый токен бесполезен.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
import threading
import time
from typing import Optional

from fastapi import Depends, HTTPException, Request
from sqlmodel import Session, delete, select

from app.database.db import get_lab_session
from app.database.models import AppUser, AuthToken

TOKEN_DAYS = 30
_SCRYPT = dict(n=2 ** 14, r=8, p=1, dklen=32)
_failures: dict[str, list[float]] = {}
_failures_lock = threading.Lock()
MAX_FAILURES = 5
WINDOW_SECONDS = 600


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt, expected = stored.split("$")
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **_SCRYPT)
    return hmac.compare_digest(digest.hex(), expected)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def as_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def issue_token(session: Session, user: AppUser) -> dict:
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=TOKEN_DAYS)
    session.exec(delete(AuthToken).where(AuthToken.expires_at < now))
    session.add(AuthToken(token_hash=token_digest(token), user_id=user.id, created_at=now, expires_at=expires))
    session.commit()
    return {"access_token": token, "token_type": "bearer", "expires_at": expires, "user": public_user(user)}


def public_user(user: AppUser) -> dict:
    return {"id": user.id, "email": user.email, "name": user.name}


def check_rate_limit(email: str):
    now = time.monotonic()
    with _failures_lock:
        recent = [t for t in _failures.get(email, []) if now - t < WINDOW_SECONDS]
        _failures[email] = recent
        if len(recent) >= MAX_FAILURES:
            raise HTTPException(429, "Слишком много неудачных попыток. Повторите через 10 минут.")


def register_failure(email: str):
    with _failures_lock:
        _failures.setdefault(email, []).append(time.monotonic())


def clear_failures(email: str):
    with _failures_lock:
        _failures.pop(email, None)


def bearer_token(request: Request) -> Optional[str]:
    header = request.headers.get("authorization", "")
    if not header:
        return None
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip() or len(token) > 256:
        raise HTTPException(401, "Неверный заголовок Authorization", headers={"WWW-Authenticate": "Bearer"})
    return token.strip()


def resolve_token(session: Session, token: str) -> AuthToken:
    row = session.get(AuthToken, token_digest(token))
    if row is None or as_utc(row.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(401, "Сессия закончилась. Войдите снова.", headers={"WWW-Authenticate": "Bearer"})
    return row


def optional_user(request: Request, session: Session = Depends(get_lab_session)) -> Optional[AppUser]:
    """Без заголовка — гость (общий словарь). С неверным токеном — 401."""
    token = bearer_token(request)
    if token is None:
        return None
    return session.get(AppUser, resolve_token(session, token).user_id)


def required_user(user: Optional[AppUser] = Depends(optional_user)) -> AppUser:
    if user is None:
        raise HTTPException(401, "Войдите в аккаунт", headers={"WWW-Authenticate": "Bearer"})
    return user


def find_user(session: Session, email: str) -> Optional[AppUser]:
    return session.exec(select(AppUser).where(AppUser.email == email)).first()
