"""Общие фикстуры ЛР 8.

Каждый тест получает собственные временные базы (database.db и lab.db в tmp_path).
Рабочие файлы проекта database.db, lab.db и .local-study/ тестами не открываются.
"""
import pytest
from fastapi.testclient import TestClient

from app.database.db import make_engine
from app.main import create_app
from app.services import mobile_auth

WORD = {"term": "resilient", "translation": "устойчивый", "example": "Children are resilient.",
        "skill": "reading", "level": "B2", "difficulty": 4}
PASSWORD = "Ielts2026"


@pytest.fixture
def lab_engine(tmp_path):
    engine = make_engine("sqlite:///" + (tmp_path / "lab-test.db").as_posix())
    yield engine
    engine.dispose()


@pytest.fixture
def api(database, lab_engine):
    engine = make_engine("sqlite:///" + database.as_posix())
    mobile_auth._failures.clear()
    with TestClient(create_app(engine, lab_engine=lab_engine)) as client:
        yield client
    engine.dispose()


def register(api, email="student@academy.test", password=PASSWORD, name="Тестовый студент"):
    response = api.post("/api/mobile/auth/register", json={"email": email, "password": password, "name": name})
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def add(api, headers=None, **changes):
    response = api.post("/api/words", json={**WORD, **changes}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()
