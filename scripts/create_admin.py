"""Создаёт (или обновляет) учётную запись администратора в lab.db.

Пароль не хранится в репозитории: он передаётся через переменную окружения
ACADEMY_ADMIN_PASSWORD или вводится с клавиатуры. В базу попадает только хеш scrypt.

    $env:ACADEMY_ADMIN_PASSWORD = "<пароль>"
    .\\.venv\\Scripts\\python -m scripts.create_admin --username alan --name "Кусымбаев Алан"
"""
import argparse
import getpass
import os
import re
import sys

from sqlmodel import Session

from app.database.db import init_lab_db, lab_engine, make_engine
from app.database.models import AppUser
from app.routers.mobile_auth import EMAIL, USERNAME
from app.services import mobile_auth


def ensure_admin(engine, username: str, name: str, email: str, password: str) -> tuple[AppUser, bool]:
    """Возвращает (пользователь, создан_ли_новый). Повторный запуск сбрасывает пароль и роль."""
    init_lab_db(engine)
    with Session(engine) as session:
        user = mobile_auth.find_by_username(session, username) or mobile_auth.find_user(session, email)
        created = user is None
        if created:
            user = AppUser(username=username, email=email, name=name, password_hash="")
        user.username, user.name, user.role, user.is_active = username, name, "admin", True
        user.password_hash = mobile_auth.hash_password(password)
        session.add(user)
        session.commit()
        session.refresh(user)
        return user, created


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--username", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", help="по умолчанию <логин>@academy.local")
    parser.add_argument("--database", help="URL базы, по умолчанию lab.db проекта")
    args = parser.parse_args(argv)
    username = args.username.strip().lower()
    email = (args.email or f"{username}@academy.local").strip().lower()
    if not re.fullmatch(USERNAME, username) or not re.fullmatch(EMAIL, email):
        sys.exit("Неверный логин или email")
    password = os.environ.get("ACADEMY_ADMIN_PASSWORD") or getpass.getpass("Пароль администратора: ")
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        sys.exit("Пароль: минимум 8 символов, буквы и цифры")
    engine = make_engine(args.database) if args.database else lab_engine
    user, created = ensure_admin(engine, username, args.name.strip(), email, password)
    print(f"{'Создан' if created else 'Обновлён'} администратор id={user.id} login={user.username} role={user.role}")


if __name__ == "__main__":
    main()
