"""Авторизация АРМ секретаря ГЭК: общий механизм для сайта и мобильного приложения.

* Пароль хранится только как хеш scrypt с уникальной солью.
* Токен доступа — случайная строка; в базе лежит лишь её SHA-256.
* Выход удаляет токен на сервере, поэтому украденный старый токен бесполезен.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import logging
import secrets
import threading
import time
from typing import Optional

from fastapi import Depends, HTTPException, Request
from sqlmodel import Session, delete, select

from app.database.db import get_session
from app.database.models import AppUser, AuthToken

logger = logging.getLogger("gek.auth")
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
    # "bearer" — тип токена по RFC 6750, а не пароль (ложное срабатывание bandit B105).
    return {"access_token": token, "token_type": "bearer", "expires_at": expires, "user": public_user(user)}  # nosec B105


def mask_email(email: str) -> str:
    """В журнал попадает только маска адреса: s***@academy.kz. Пароли и токены не логируются никогда."""
    name, _, domain = str(email).partition("@")
    return f"{name[:1]}***@{domain}" if domain else "***"


def audit(event: str, email: str):
    logger.info("auth %s user=%s", event, mask_email(email))


def public_user(user: AppUser) -> dict:
    return {"id": user.id, "username": user.username, "email": user.email, "name": user.name,
            "role": user.role, "member_id": user.member_id}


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


def optional_user(request: Request, session: Session = Depends(get_session)) -> Optional[AppUser]:
    """Без заголовка — None (дальше required_user вернёт 401). С неверным токеном — 401."""
    token = bearer_token(request)
    if token is None:
        return None
    try:
        user = session.get(AppUser, resolve_token(session, token).user_id)
        if user is not None:
            session.expunge(user)  # поля уже загружены и остаются доступны без соединения
    finally:
        # Нагрузочный тест 150 VU (BUG15): зависимость выполняется в отдельном потоке, и
        # открытое здесь соединение удерживалось, пока сам обработчик ждал свободный поток.
        # Возвращаем соединение в пул сразу после проверки токена.
        session.rollback()
    if user is None or not user.is_active:
        raise HTTPException(401, "Аккаунт заблокирован или удалён. Войдите снова.", headers={"WWW-Authenticate": "Bearer"})
    return user


def required_user(user: Optional[AppUser] = Depends(optional_user)) -> AppUser:
    if user is None:
        raise HTTPException(401, "Войдите в аккаунт", headers={"WWW-Authenticate": "Bearer"})
    return user


def required_admin(user: AppUser = Depends(required_user)) -> AppUser:
    """Разграничение прав: панель администратора доступна только роли admin (иначе 403)."""
    if user.role != "admin":
        raise HTTPException(403, "Недостаточно прав: нужна роль администратора")
    return user


ROLE_NAMES = {"admin": "администратор", "chair": "председатель ГЭК", "secretary": "секретарь",
              "member": "член комиссии"}


def require_roles(*roles: str):
    """Зависимость FastAPI: пропускает только перечисленные роли, остальным — 403.

    Права проверяет сервер на каждом запросе: скрытая в интерфейсе кнопка не является защитой.
    """
    allowed = ", ".join(ROLE_NAMES[role] for role in roles)

    def dependency(user: AppUser = Depends(required_user)) -> AppUser:
        if user.role not in roles:
            raise HTTPException(403, f"Недостаточно прав. Действие доступно ролям: {allowed}")
        return user
    return dependency


def find_user(session: Session, email: str) -> Optional[AppUser]:
    return session.exec(select(AppUser).where(AppUser.email == email)).first()


def find_by_username(session: Session, username: str) -> Optional[AppUser]:
    return session.exec(select(AppUser).where(AppUser.username == username)).first()


def find_by_login(session: Session, login: str) -> Optional[AppUser]:
    """Вход по логину или email: строка с «@» ищется по email, иначе по логину."""
    return find_user(session, login) if "@" in login else find_by_username(session, login)


def revoke_tokens(session: Session, user_id: int):
    session.exec(delete(AuthToken).where(AuthToken.user_id == user_id))
