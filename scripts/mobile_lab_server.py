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


def make_app(shared_lab=False):
    target = prepare()
    os.environ['ACADEMY_AUTH_MODE'] = 'local'
    os.environ['ACADEMY_ENV'] = 'development'
    os.environ['ACADEMY_SERVE_FRONTEND'] = '0'
    os.environ['ACADEMY_DATABASE_URL'] = 'sqlite:///' + target.as_posix()
    # --shared-lab: аккаунты и словари из lab.db проекта — те же, что видит админ-панель сайта.
    lab = ROOT / 'lab.db' if shared_lab else target.parent / 'lab.db'
    os.environ['ACADEMY_LAB_DATABASE_URL'] = 'sqlite:///' + lab.as_posix()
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
    parser.add_argument('--shared-lab', action='store_true', help='использовать lab.db проекта (демонстрация вместе с сайтом)')
    args = parser.parse_args()
    uvicorn.run(make_app(args.shared_lab), host='127.0.0.1', port=args.port)
