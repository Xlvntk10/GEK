"""ЛР 7: интеграционные тесты REST API «Мой словарь» и мобильной авторизации.

TestClient вызывает приложение напрямую, без запуска uvicorn. Каждый тест получает
чистые временные базы database.db и lab.db, поэтому рабочие данные не меняются.
"""
import pytest
from fastapi.testclient import TestClient

from app.database.db import make_engine
from app.main import create_app
from app.services import mobile_auth

WORD = {"term": "resilient", "translation": "устойчивый", "example": "Children are resilient.",
        "skill": "reading", "level": "B2", "difficulty": 4}


@pytest.fixture
def api(database, tmp_path):
    engine = make_engine("sqlite:///" + database.as_posix())
    lab = make_engine("sqlite:///" + (tmp_path / "lab.db").as_posix())
    mobile_auth._failures.clear()
    with TestClient(create_app(engine, lab_engine=lab)) as client:
        yield client
    engine.dispose()
    lab.dispose()


def add(api, headers=None, **changes):
    response = api.post("/api/words", json={**WORD, **changes}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def register(api, email="student@academy.kz", password="Ielts2026", name="Аружан"):
    response = api.post("/api/mobile/auth/register", json={"email": email, "password": password, "name": name})
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


# --- ЛР 3: GET и POST ---------------------------------------------------------

def test_get_words_returns_200_and_list(api):
    response = api.get("/api/words")
    assert response.status_code == 200
    assert response.json() == []
    assert response.headers["x-total-count"] == "0"


def test_post_word_returns_201_and_created_object(api):
    response = api.post("/api/words", json=WORD)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0 and body["term"] == "resilient" and body["is_learned"] is False
    assert api.get(f"/api/words/{body['id']}").json()["translation"] == "устойчивый"


@pytest.mark.parametrize("bad", [
    {"term": "   "},                 # пустое название
    {"difficulty": 0},               # вне диапазона 1..5
    {"difficulty": 9},
    {"level": "Z9"},                 # неизвестный уровень
    {"skill": "cooking"},            # неизвестный навык
    {"id": 999},                     # подделка системного поля запрещена
])
def test_post_invalid_data_returns_422(api, bad):
    assert api.post("/api/words", json={**WORD, **bad}).status_code == 422


def test_get_missing_word_returns_404(api):
    response = api.get("/api/words/424242")
    assert response.status_code == 404
    assert "не найдено" in response.json()["detail"]


def test_duplicate_term_returns_409(api):
    add(api)
    assert api.post("/api/words", json=WORD).status_code == 409


# --- ЛР 4: PATCH, DELETE, фильтрация ------------------------------------------

def test_patch_changes_only_sent_fields(api):
    word = add(api)
    response = api.patch(f"/api/words/{word['id']}", json={"difficulty": 2})
    assert response.status_code == 200
    after = api.get(f"/api/words/{word['id']}").json()
    assert after["difficulty"] == 2
    assert {k: after[k] for k in ("term", "translation", "level", "skill")} == \
        {k: word[k] for k in ("term", "translation", "level", "skill")}


@pytest.mark.parametrize("bad", [{}, {"term": None}, {"difficulty": 6}, {"owner_id": 5}])
def test_patch_rejects_invalid_or_empty_changes(api, bad):
    word = add(api)
    assert api.patch(f"/api/words/{word['id']}", json=bad).status_code == 422


def test_delete_removes_row_and_then_patch_returns_404(api):
    word = add(api)
    response = api.delete(f"/api/words/{word['id']}")
    assert response.status_code == 200
    assert response.json()["deleted"] is True
    assert api.get(f"/api/words/{word['id']}").status_code == 404
    assert api.patch(f"/api/words/{word['id']}", json={"difficulty": 1}).status_code == 404
    assert api.delete(f"/api/words/{word['id']}").status_code == 404


def test_search_filters_and_sorting(api):
    add(api, term="abundant", translation="обильный", difficulty=2, skill="writing", level="B1")
    add(api, term="meticulous", translation="тщательный", difficulty=5, skill="writing", level="C1")
    add(api, term="commute", translation="поездка на работу", difficulty=1, skill="listening", level="A2",
        is_learned=True)
    terms = lambda r: [w["term"] for w in r.json()]  # noqa: E731
    assert terms(api.get("/api/words", params={"search": "METIC"})) == ["meticulous"]
    assert terms(api.get("/api/words", params={"search": "поездка"})) == ["commute"]
    assert terms(api.get("/api/words", params={"skill": "writing", "sort_by": "term", "order": "asc"})) == \
        ["abundant", "meticulous"]
    assert terms(api.get("/api/words", params={"min_difficulty": 2, "max_difficulty": 4})) == ["abundant"]
    assert terms(api.get("/api/words", params={"is_learned": True})) == ["commute"]
    assert terms(api.get("/api/words", params={"sort_by": "difficulty", "order": "desc"}))[0] == "meticulous"
    assert api.get("/api/words", params={"limit": 1}).headers["x-total-count"] == "3"


def test_search_is_safe_against_sql_injection(api):
    add(api)
    response = api.get("/api/words", params={"search": "%' OR 1=1 --"})
    assert response.status_code == 200 and response.json() == []


def test_invalid_range_returns_422(api):
    assert api.get("/api/words", params={"min_difficulty": 4, "max_difficulty": 2}).status_code == 422
    assert api.get("/api/words", params={"sort_by": "password"}).status_code == 422


# --- ЛР 10: регистрация, вход, выход, изоляция данных -------------------------

def test_register_login_me_logout(api):
    headers = register(api)
    me = api.get("/api/mobile/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["email"] == "student@academy.kz"
    login = api.post("/api/mobile/auth/login", json={"email": "STUDENT@academy.kz", "password": "Ielts2026"})
    assert login.status_code == 200 and login.json()["token_type"] == "bearer"
    assert api.post("/api/mobile/auth/logout", headers=headers).json() == {"signed_out": True}
    assert api.get("/api/mobile/auth/me", headers=headers).status_code == 401


def test_auth_error_scenarios(api):
    register(api)
    assert api.post("/api/mobile/auth/register",
                    json={"email": "student@academy.kz", "password": "Ielts2026", "name": "X"}).status_code == 409
    assert api.post("/api/mobile/auth/register",
                    json={"email": "new@academy.kz", "password": "short", "name": "X"}).status_code == 422
    assert api.post("/api/mobile/auth/register",
                    json={"email": "not-an-email", "password": "Ielts2026", "name": "X"}).status_code == 422
    wrong = api.post("/api/mobile/auth/login", json={"email": "student@academy.kz", "password": "Wrong2026"})
    assert wrong.status_code == 401 and wrong.json()["detail"] == "Неверный email или пароль"
    assert api.get("/api/mobile/auth/me").status_code == 401
    assert api.get("/api/words", headers={"Authorization": "Bearer forged"}).status_code == 401


def test_login_rate_limit_returns_429(api):
    register(api, email="limit@academy.kz")
    for _ in range(mobile_auth.MAX_FAILURES):
        api.post("/api/mobile/auth/login", json={"email": "limit@academy.kz", "password": "Wrong2026"})
    blocked = api.post("/api/mobile/auth/login", json={"email": "limit@academy.kz", "password": "Ielts2026"})
    assert blocked.status_code == 429


def test_each_user_sees_only_own_words(api):
    first, second = register(api, email="a@academy.kz"), register(api, email="b@academy.kz")
    own = add(api, headers=first, term="private")
    add(api, term="shared")
    assert [w["term"] for w in api.get("/api/words", headers=first).json()] == ["private"]
    assert api.get("/api/words", headers=second).json() == []
    assert [w["term"] for w in api.get("/api/words").json()] == ["shared"]
    assert api.get(f"/api/words/{own['id']}", headers=second).status_code == 404
    assert api.delete(f"/api/words/{own['id']}", headers=second).status_code == 404
    # Одно и то же слово могут хранить разные пользователи.
    add(api, headers=second, term="private")


def test_password_is_not_stored_in_plain_text():
    stored = mobile_auth.hash_password("Ielts2026")
    assert "Ielts2026" not in stored and stored.startswith("scrypt$")
    assert mobile_auth.verify_password("Ielts2026", stored)
    assert not mobile_auth.verify_password("ielts2026", stored)
