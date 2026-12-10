"""Общие фикстуры тестов АРМ ГЭК.

Каждый тест получает собственную временную базу в tmp_path (рабочий gek.db не открывается).
База заполняется seed(): пять членов комиссии и группа ИС-24 А4 из 20 студентов.
Аккаунты ролей создаются напрямую в базе, токены выдаёт тот же код, что и при входе.
"""
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.database.db import make_engine
from app.database.models import AppUser, CommissionMember, Defense, StudyGroup
from app.main import create_app
from app.services import auth
from seed import seed

PASSWORD = "Gek2026pass"
_HASH = auth.hash_password(PASSWORD)  # один хеш на все тесты: scrypt намеренно медленный


@pytest.fixture
def engine(tmp_path):
    result = make_engine("sqlite:///" + (tmp_path / "gek-test.db").as_posix())
    seed(result)
    yield result
    result.dispose()


@pytest.fixture
def api(engine):
    auth._failures.clear()
    with TestClient(create_app(engine)) as client:
        yield client


def make_account(engine, role: str, position=None, username=None) -> dict:
    """Создаёт аккаунт роли (председатель — место 0, член — место position) и возвращает заголовки."""
    username = username or (f"{role}{position}" if position is not None else role)
    with Session(engine) as session:
        member_id = None
        if position is not None:
            member_id = session.exec(select(CommissionMember.id).where(CommissionMember.position == position)).one()
        user = AppUser(username=username, email=f"{username}@gek.test", name=username.title(), role=role,
                       member_id=member_id, password_hash=_HASH)
        session.add(user)
        session.commit()
        session.refresh(user)
        token = auth.issue_token(session, user)["access_token"]
    return {"Authorization": "Bearer " + token}


@pytest.fixture
def admin(engine):
    return make_account(engine, "admin")


@pytest.fixture
def secretary(engine):
    return make_account(engine, "secretary")


@pytest.fixture
def chair(engine):
    return make_account(engine, "chair", 0)


@pytest.fixture
def members(engine):
    """Четыре члена комиссии (места 1–4)."""
    return [make_account(engine, "member", position) for position in range(1, 5)]


@pytest.fixture
def group_id(engine):
    with Session(engine) as session:
        return session.exec(select(StudyGroup.id)).one()


def current_id(engine, group) -> int:
    with Session(engine) as session:
        return session.exec(select(Defense.id).where(Defense.group_id == group, Defense.status == "current")).one()


def score_all(api, defense_id, chair, members, values=(5, 4, 5, 4, 4)):
    """Все пять членов комиссии ставят оценки; возвращает последнюю карточку."""
    response = None
    for headers, value in zip([chair, *members], values):
        response = api.put(f"/api/defenses/{defense_id}/score", json={"value": value}, headers=headers)
        assert response.status_code == 200, response.text
    return response.json()


PROJECT = {"student_name": "Тестов Тест Тестович", "assessment_type": "project",
           "topic": "Информационная система учёта практики", "supervisor": "А. Б. Руководитель",
           "reviewer": "В. Г. Рецензент"}


def add_defense(api, headers, group, **changes):
    response = api.post("/api/defenses", json={**PROJECT, "group_id": group, **changes}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()
