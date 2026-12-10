"""Подготовка базы при старте контейнера бэкенда (ЛР 6).

* Применяем миграции Alembic (новая база создаётся, существующая обновляется с копией).
* Добавляем состав ГЭК и группу ИС-24 А4, если их ещё нет (seed идемпотентен).
"""
import os
from pathlib import Path

from sqlalchemy import make_url

from scripts.prepare_db import migrate


def main():
    url = os.environ.get("GEK_DATABASE_URL", "sqlite:////data/gek.db")
    path = Path(make_url(url).database)
    migrate(path)
    from seed import seed  # импорт после миграции: модуль app.database читает GEK_DATABASE_URL
    print("Начальные данные:", seed())


if __name__ == "__main__":
    main()
