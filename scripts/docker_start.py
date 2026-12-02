"""Подготовка баз при старте контейнера бэкенда (ЛР 6).

* Новая база: применяем все миграции Alembic (уроки, IELTS-тесты, словарь).
* Существующая база с устаревшей схемой: безопасная миграция с резервной копией.
* Затем создаём таблицы lab.db и добавляем демо-слова, если словарь пуст.
"""
import os
from pathlib import Path
import sqlite3
from contextlib import closing

from scripts.prepare_db import migrate, prepare

HEAD = "0009_offline_sync"


def database_path() -> Path:
    url = os.environ.get("ACADEMY_DATABASE_URL", "sqlite:///database.db")
    if not url.startswith("sqlite:///"):
        raise SystemExit("docker_start поддерживает только SQLite")
    return Path(url.removeprefix("sqlite:///"))


def revision(path: Path):
    with closing(sqlite3.connect(path)) as db:
        try:
            return db.execute("SELECT version_num FROM alembic_version").fetchone()[0]
        except sqlite3.Error:
            return None


def main():
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        print(f"Создаю базу {path}")
        migrate(path)
    elif revision(path) != HEAD:
        prepare(path, path.parent / "backups")
    else:
        print(f"База {path} готова, схема {HEAD}")
    from seed import seed_words
    seed_words()


if __name__ == "__main__":
    main()
