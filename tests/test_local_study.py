import os
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from scripts.local_study import ORIGIN, launch, local_environment, make_app, prepare
from scripts.prepare_db import snapshot


def test_preparation_preserves_source_and_refuses_to_replace_study_progress(database, tmp_path):
    root = tmp_path / 'laptop'
    root.mkdir()
    before = snapshot(database)
    record = prepare(database, root)
    assert snapshot(root / '.local-study/profile.db') == before
    assert snapshot(database) == before
    assert record['cloud_sync'] is False
    with pytest.raises(RuntimeError, match='refusing to overwrite'):
        prepare(database, root)
    assert snapshot(root / '.local-study/profile.db') == before


def test_launcher_ignores_cloud_configuration(monkeypatch, tmp_path):
    monkeypatch.setenv('DATABASE_URL', 'postgresql://unused/unused')
    monkeypatch.setenv('ACADEMY_DATABASE_URL', 'postgresql://unused/unused')
    monkeypatch.setenv('ACADEMY_AUTH_MODE', 'supabase')
    monkeypatch.setenv('SUPABASE_URL', 'https://unused.invalid')
    monkeypatch.setenv('PGPASSWORD', 'unused-test-value')
    env = local_environment(tmp_path)
    assert env['ACADEMY_AUTH_MODE'] == 'local'
    assert env['ACADEMY_DATABASE_URL'].startswith('sqlite:///')
    assert not {'DATABASE_URL', 'SUPABASE_URL', 'PGPASSWORD'} & env.keys()


def test_denied_port_probe_does_not_start_another_server(monkeypatch, tmp_path):
    monkeypatch.setattr('scripts.local_study.configuration', lambda root: {'instance': 'test'})
    monkeypatch.setattr('scripts.local_study.own_server', lambda instance: False)
    class DeniedSocket:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def connect_ex(self, address):
            return 10013
    monkeypatch.setattr('scripts.local_study.socket.socket', DeniedSocket)
    with pytest.raises(RuntimeError, match='no duplicate server'):
        launch(open_browser=False, root=tmp_path)
    assert not (tmp_path / 'backups').exists()


def test_local_learning_survives_restart_without_touching_original(database, tmp_path, monkeypatch):
    monkeypatch.setattr(os, 'environ', os.environ.copy())
    root = tmp_path / 'laptop'
    root.mkdir()
    (root / 'frontend/dist-local').mkdir(parents=True)
    (root / 'frontend/dist-local/index.html').write_text('<main>Academy AI</main>')
    before = snapshot(database)
    record = prepare(database, root)
    app = make_app(root)
    with TestClient(app, base_url=ORIGIN) as client:
        assert 'Academy AI' in client.get('/').text
        assert client.get('/api/auth/session').json() == {'mode': 'local', 'user': None}
        assert client.get('/api/local-study/status').json()['instance'] == record['instance']
        lesson = client.get('/api/lessons').json()[0]
        path = '/api/lessons/' + lesson['slug'] + '/runs'
        body = {'request_id': str(uuid4())}
        assert client.post(path, json=body, headers={'Origin': 'https://other.invalid'}).status_code == 403
        created = client.post(path, json=body, headers={'Origin': ORIGIN, 'X-Academy-Request': '1'})
        assert created.status_code == 200
        run = created.json()
    app.state.engine.dispose()
    restarted = make_app(root)
    with TestClient(restarted, base_url=ORIGIN) as client:
        assert client.get('/api/runs/' + run['id']).json()['id'] == run['id']
        assert client.get('/api/health').json()['status'] == 'ok'
        assert client.get('/api/health', headers={'Host': 'outside.invalid'}).status_code == 400
    restarted.state.engine.dispose()
    assert snapshot(database) == before
