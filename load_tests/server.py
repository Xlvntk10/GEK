"""Изолированный сервер для нагрузочного теста.

Создаёт новые пустые базы в .test-artifacts/load-test/<run>/ и запускает uvicorn
на 127.0.0.1. Рабочие database.db, lab.db и .local-study/ не используются.
"""
import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def make_app(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("database.db", "lab.db"):
        (folder / name).unlink(missing_ok=True)
    from scripts.prepare_db import migrate
    migrate(folder / "database.db")
    os.environ.update({"ACADEMY_AUTH_MODE": "local", "ACADEMY_ENV": "development", "ACADEMY_SERVE_FRONTEND": "0",
                       "ACADEMY_LAB_DATABASE_URL": "sqlite:///" + (folder / "lab.db").as_posix()})
    from app.database.db import make_engine
    from app.main import create_app
    main_engine = make_engine("sqlite:///" + (folder / "database.db").as_posix())
    lab_engine = make_engine(os.environ["ACADEMY_LAB_DATABASE_URL"])
    app = create_app(main_engine, lab_engine=lab_engine)

    @app.get("/api/_loadtest/pool", include_in_schema=False)
    def pool_state():
        """Только для нагрузочного сервера: занятые соединения пулов (стабильность работы с БД)."""
        return {name: {"checked_out": engine.pool.checkedout(), "size": engine.pool.size(),
                       "overflow": engine.pool.overflow()}
                for name, engine in (("main", main_engine), ("lab", lab_engine))}

    return app


if __name__ == "__main__":
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--folder", default=str(ROOT / ".test-artifacts/load-test/server"))
    args = parser.parse_args()
    uvicorn.run(make_app(Path(args.folder)), host="127.0.0.1", port=args.port, log_level="warning")
