"""Mobile uses the same IELTS routes and database as the React client."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from app.database.db import make_engine
from app.main import create_app


def start(client):
    response = client.post('/api/ielts/tests/writing-task2/runs',
                           json={'request_id': str(uuid4())})
    assert response.status_code == 200
    return response.json()


def test_mobile_web_crud_shared_database_and_restart(client, database):
    run = start(client)
    url = f"/api/ielts/runs/{run['id']}"
    engine = make_engine('sqlite:///' + database.as_posix())
    try:
        with TestClient(create_app(engine)) as web:
            assert web.get(url).json()['revision'] == 0
            saved = web.post(url + '/save', json={'revision': 0, 'text': 'My IELTS essay.'})
            assert saved.status_code == 200
            assert client.get(url).json()['text'] == 'My IELTS essay.'
            assert client.post(url + '/delete', json={'revision': 0}).status_code == 409
            assert client.post(url + '/delete', json={'revision': 1}).status_code == 200
            assert web.get(url).status_code == 404
            assert web.get('/api/ielts/history').json() == []
        with TestClient(create_app(engine)) as restarted:
            assert restarted.get(url).status_code == 404
    finally:
        engine.dispose()


def test_completed_work_cannot_be_deleted(client):
    run = start(client)
    url = f"/api/ielts/runs/{run['id']}"
    saved = client.post(url + '/submit', json={'revision': 0, 'text': 'My essay.'}).json()
    assert client.post(url + '/delete', json={'revision': saved['revision']}).status_code == 409
    assert client.get(url).json()['submitted_at']


@pytest.mark.parametrize('payload', [{}, {'revision': -1}, {'revision': '0'},
                                    {'revision': True}, {'revision': 0, 'force': True}])
def test_delete_requires_valid_revision(client, payload):
    run = start(client)
    assert client.post(f"/api/ielts/runs/{run['id']}/delete", json=payload).status_code == 422
    assert client.get(f"/api/ielts/runs/{run['id']}").status_code == 200


def test_missing_and_invalid_draft_ids(client):
    assert client.post('/api/ielts/runs/not-a-uuid/delete', json={'revision': 0}).status_code == 422
    assert client.post(f'/api/ielts/runs/{uuid4()}/delete', json={'revision': 0}).status_code == 404


def test_start_retry_does_not_duplicate_mobile_work(client):
    request_id = str(uuid4())
    for _ in range(2):
        assert client.post('/api/ielts/tests/writing-task2/runs',
                           json={'request_id': request_id}).status_code == 200
    assert len(client.get('/api/ielts/history').json()) == 1
