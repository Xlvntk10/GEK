"""Isolated lab server. Copies existing SQLite once; never writes study databases."""
import argparse
import os
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]


def prepare():
    target = ROOT / '.test-artifacts/mobile-labs/profile.db'
    source = ROOT / '.local-study/profile.db'
    if not source.exists():
        source = ROOT / 'database.db'
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as original:
            with sqlite3.connect(target) as copied:
                original.backup(copied)
    return target


def make_app():
    target = prepare()
    os.environ['ACADEMY_AUTH_MODE'] = 'local'
    os.environ['ACADEMY_ENV'] = 'development'
    os.environ['ACADEMY_SERVE_FRONTEND'] = '0'
    os.environ['ACADEMY_DATABASE_URL'] = 'sqlite:///' + target.as_posix()
    os.environ['ACADEMY_LAB_DATABASE_URL'] = 'sqlite:///' + (target.parent / 'lab.db').as_posix()
    from app.database.db import make_engine
    from app.main import create_app
    from app.web import mount_frontend
    application = create_app(make_engine(os.environ['ACADEMY_DATABASE_URL']))
    mount_frontend(application)
    return application


if __name__ == '__main__':
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8027)
    args = parser.parse_args()
    uvicorn.run(make_app(), host='127.0.0.1', port=args.port)
