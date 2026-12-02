"""Single-user laptop launcher. Never imports into or connects to the cloud."""
import argparse
import errno
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler
import webbrowser
from uuid import uuid4

from scripts.prepare_db import backup, snapshot, verify

ROOT = Path(__file__).resolve().parents[1]
PORT = 8017
ORIGIN = f"http://127.0.0.1:{PORT}"


def local_environment(root):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('ACADEMY_', 'SUPABASE_', 'MIGRATION_', 'VITE_'))
           and key not in {'DATABASE_URL', 'PGPASSWORD', 'PGPASSFILE', 'PGSERVICE'}}
    env.update(ACADEMY_AUTH_MODE='local', ACADEMY_ENV='development',
               ACADEMY_SERVE_FRONTEND='0',
               ACADEMY_DATABASE_URL='sqlite:///' + (root / '.local-study/profile.db').as_posix())
    return env


def stamp():
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')


def prepare(source, root=ROOT):
    source = source.resolve()
    directory = root / '.local-study'
    target = directory / 'profile.db'
    if target.exists() or (directory / 'bootstrap.json').exists():
        raise RuntimeError('Local study already prepared; refusing to overwrite progress.')
    verify(source)
    before_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    before = snapshot(source)
    saved = root / 'backups' / ('local-study-initial-' + stamp()) / 'profile.db'
    saved.parent.mkdir(parents=True)
    backup(source, saved)
    directory.mkdir(exist_ok=True)
    backup(saved, target)
    if snapshot(source) != before or snapshot(saved) != before or snapshot(target) != before:
        raise RuntimeError('Source changed during preparation; do not start local study.')
    if hashlib.sha256(source.read_bytes()).hexdigest() != before_hash:
        raise RuntimeError('Source file changed during preparation.')
    record = {'instance': str(uuid4()), 'source': str(source), 'source_sha256': before_hash,
              'initial_backup': str(saved), 'mode': 'laptop', 'cloud_sync': False}
    (directory / 'bootstrap.json').write_text(json.dumps(record, indent=2), encoding='utf8')
    return record


def configuration(root=ROOT):
    record = json.loads((root / '.local-study/bootstrap.json').read_text(encoding='utf8'))
    verify(root / '.local-study/profile.db')
    if not (root / 'frontend/dist-local/index.html').is_file():
        raise RuntimeError('Local frontend build is missing.')
    return record


def make_app(root=ROOT):
    # Set this before importing app modules: their default engine reads the environment.
    cleaned = local_environment(root)
    for key in tuple(os.environ):
        if key not in cleaned:
            del os.environ[key]
    os.environ.update(cleaned)
    record = configuration(root)
    from app.database.db import make_engine
    from app.main import create_app
    from app.web import mount_frontend
    from fastapi.responses import JSONResponse
    from starlette.middleware.trustedhost import TrustedHostMiddleware
    app = create_app(make_engine(cleaned['ACADEMY_DATABASE_URL']))
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1'])

    @app.middleware('http')
    async def local_requests(request, call_next):
        if request.method not in {'GET', 'HEAD', 'OPTIONS'}:
            if request.headers.get('origin') != ORIGIN or request.headers.get('x-academy-request') != '1':
                return JSONResponse({'detail': 'Open Academy AI on this laptop to save changes.'}, status_code=403)
        return await call_next(request)

    @app.get('/api/local-study/status')
    def status():
        return {'mode': 'laptop', 'instance': record['instance'], 'cloud_sync': False}

    # create_app's API-only home precedes the shell catch-all; remove just that route.
    app.router.routes = [route for route in app.router.routes if getattr(route, 'path', None) != '/']
    mount_frontend(app, root / 'frontend/dist-local')
    return app


def own_server(instance):
    try:
        with build_opener(ProxyHandler({})).open(ORIGIN + '/api/local-study/status', timeout=1) as response:
            value = json.load(response)
        return value == {'mode': 'laptop', 'instance': instance, 'cloud_sync': False}
    except Exception:
        return False


def launch(open_browser=True, root=ROOT):
    record = configuration(root)
    if not own_server(record['instance']):
        with socket.socket() as probe:
            connection = probe.connect_ex(('127.0.0.1', PORT))
            if connection == 0:
                raise RuntimeError('Port 8017 is occupied by another application. Nothing was stopped.')
            if connection not in {errno.ECONNREFUSED, 10061}:
                raise RuntimeError('Cannot check local port access; no duplicate server was started.')
        saved = root / 'backups' / ('local-study-' + stamp()) / 'profile.db'
        saved.parent.mkdir(parents=True)
        backup(root / '.local-study/profile.db', saved)
        executable = root / '.venv/Scripts/pythonw.exe'
        if not executable.exists():
            executable = Path(sys.executable)
        with (root / '.local-study/server.log').open('ab') as log:
            process = subprocess.Popen([str(executable), '-m', 'scripts.local_study', '--serve'],
                cwd=root, env=local_environment(root), stdin=subprocess.DEVNULL,
                stdout=log, stderr=log, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        for _ in range(60):
            if own_server(record['instance']):
                break
            if process.poll() is not None:
                raise RuntimeError('Local server stopped; inspect .local-study/server.log.')
            time.sleep(0.5)
        else:
            raise RuntimeError('Local server has not become ready; no duplicate server was started.')
    if open_browser:
        webbrowser.open(ORIGIN + '/#today')
    print('LOCAL_STUDY_READY ' + ORIGIN)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-source', type=Path)
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    if args.prepare_source:
        prepare(args.prepare_source)
        print('LOCAL_PROFILE_COPIED_AND_VERIFIED')
    elif args.serve:
        import uvicorn
        uvicorn.run(make_app(), host='127.0.0.1', port=PORT, access_log=False)
    else:
        launch(open_browser=not args.no_browser)
