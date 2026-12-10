"""Подключение к базе данных АРМ секретаря ГЭК (SQLite через SQLModel / SQLAlchemy).

Адрес базы берётся из переменной окружения GEK_DATABASE_URL. По умолчанию — файл
gek.db в корне проекта. Тесты передают в create_app собственный движок с временной базой.
"""
from pathlib import Path
import os

from fastapi import Request
from sqlalchemy import event, make_url
from sqlmodel import Session, SQLModel, create_engine

ROOT = Path(__file__).resolve().parents[2]
DATABASE_URL = os.environ.get("GEK_DATABASE_URL") or f"sqlite:///{(ROOT / 'gek.db').as_posix()}"


def unicode_lower(value):
    return value.lower() if isinstance(value, str) else value


def enable_foreign_keys(connection, _):
    """SQLite проверяет внешние ключи только после включения PRAGMA.

    Встроенная функция SQLite lower() меняет регистр только у латиницы, поэтому поиск
    «кусымбаев» не находил «Кусымбаев». Заменяем её на Python str.lower() (Юникод,
    включая казахские буквы Қ, Ұ, Ә…).
    """
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
    connection.create_function("lower", 1, unicode_lower, deterministic=True)


def make_engine(url: str = DATABASE_URL):
    # ЛР 8, нагрузочный тест (BUG11): пул по умолчанию (5 + 10) меньше пула потоков FastAPI (40).
    # При 100 пользователях потоки ждали соединение 30 с → TimeoutError → 500.
    # Пул 20 + 30 покрывает все потоки; SQLite-соединение дешёвое (локальный файл).
    # In-memory SQLite (sqlite://) использует SingletonThreadPool без этих параметров.
    in_memory = make_url(url).database in (None, "", ":memory:")
    pool = {} if in_memory else {"pool_size": 20, "max_overflow": 30, "pool_timeout": 10}
    result = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30}, **pool)
    event.listen(result, "connect", enable_foreign_keys)
    return result


engine = make_engine()


def init_db(target=None):
    """Создаёт недостающие таблицы (CREATE TABLE IF NOT EXISTS). Схема описана в models.py."""
    from app.database import models  # noqa: F401 — регистрируем таблицы
    target = target if target is not None else engine
    if not getattr(target, "_gek_ready", False):
        SQLModel.metadata.create_all(target)
        target._gek_ready = True
    return target


def get_session(request: Request):
    """Зависимость FastAPI: одна сессия на запрос, закрывается автоматически."""
    target = init_db(request.app.state.engine)
    with Session(target) as session:
        yield session
