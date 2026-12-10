"""Применение миграций Alembic к базе АРМ ГЭК (с резервной копией существующего файла).

    python -m scripts.prepare_db                 # gek.db проекта
    python -m scripts.prepare_db --database путь.db
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[1]


def alembic_config(path: Path) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.attributes["database_url"] = "sqlite:///" + Path(path).resolve().as_posix()
    return config


def backup(path: Path, directory: Path | None = None) -> Path:
    """Копия через sqlite3 backup API (согласованная даже при открытом соединении)."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    target = (directory or ROOT / "backups") / f"{Path(path).stem}-{stamp}.db"
    target.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
    return target


def verify(path: Path):
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise RuntimeError(f"Проверка целостности не пройдена: {path}")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError(f"Нарушены внешние ключи: {path}")


def migrate(path: Path, backup_dir: Path | None = None):
    """Новая база — все миграции с нуля; существующая — резервная копия и обновление до head."""
    path = Path(path)
    if path.exists() and path.stat().st_size:
        verify(path)
        backup(path, backup_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    command.upgrade(alembic_config(path), "head")
    verify(path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--database", default=str(ROOT / "gek.db"))
    print("Миграции применены:", migrate(Path(parser.parse_args().database)))
