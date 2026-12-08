"""ЛР 8, п. 2 — интеграционное тестирование REST API.

Запросы проходят весь стек: HTTP-клиент → FastAPI (роутеры, зависимости, валидация)
→ SQLModel → временная SQLite-база. Проверяются GET/POST/PATCH/DELETE, статусы
200, 201, 400, 401, 403, 404, 409, 422, пустые данные, некорректный JSON,
несуществующие записи и защита ресурсов.
"""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from scripts.local_study import ORIGIN, make_app, prepare
from tests.lab8.conftest import WORD, add, register


# --- Полный CRUD-цикл ---------------------------------------------------------

def test_it01_full_crud_cycle_get_post_patch_delete(api):
    assert api.get("/api/words").status_code == 200
    created = api.post("/api/words", json=WORD)
    assert created.status_code == 201
    word_id = created.json()["id"]

    read = api.get(f"/api/words/{word_id}")
    assert read.status_code == 200 and read.json()["term"] == "resilient"

    patched = api.patch(f"/api/words/{word_id}", json={"is_learned": True, "difficulty": 2})
    assert patched.status_code == 200
    assert patched.json()["is_learned"] is True and patched.json()["translation"] == "устойчивый"

    deleted = api.delete(f"/api/words/{word_id}")
    assert deleted.status_code == 200 and deleted.json()["deleted"] is True
    assert api.get(f"/api/words/{word_id}").status_code == 404


def test_it02_list_supports_search_filter_sort_and_total_header(api):
    add(api, term="resilient", skill="reading", difficulty=4, example="")
    add(api, term="meticulous", skill="writing", difficulty=5, example="")
    add(api, term="rapid", skill="listening", difficulty=1, example="")
    response = api.get("/api/words", params={"search": "resil", "min_difficulty": 2, "sort_by": "term", "order": "asc"})
    assert response.status_code == 200
    assert [w["term"] for w in response.json()] == ["resilient"]
    assert response.headers["x-total-count"] == "1"
    assert [w["term"] for w in api.get("/api/words", params={"skill": "writing"}).json()] == ["meticulous"]


# --- Пустые данные и некорректный JSON -----------------------------------------

@pytest.mark.parametrize("body", [{}, {"term": "", "translation": ""}, {"term": "   ", "translation": "x"}])
def test_it03_empty_data_returns_422_and_nothing_is_saved(api, body):
    response = api.post("/api/words", json=body)
    assert response.status_code == 422
    assert api.get("/api/words").json() == []


@pytest.mark.parametrize("raw", ['{"term": "word", ', "not json at all", '{"term": }'])
def test_it04_malformed_json_returns_400(api, raw):
    response = api.post("/api/words", content=raw, headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert response.json()["detail"] == "Некорректный JSON в теле запроса"
    assert api.get("/api/words").json() == []


def test_it05_malformed_json_on_patch_and_login_returns_400(api):
    word = add(api)
    bad = {"Content-Type": "application/json"}
    assert api.patch(f"/api/words/{word['id']}", content="{oops", headers=bad).status_code == 400
    assert api.post("/api/mobile/auth/login", content="{", headers=bad).status_code == 400


def test_it06_empty_patch_returns_422(api):
    word = add(api)
    assert api.patch(f"/api/words/{word['id']}", json={}).status_code == 422


# --- Несуществующие записи -----------------------------------------------------

@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_it07_missing_record_returns_404(api, method):
    kwargs = {"json": {"difficulty": 2}} if method == "patch" else {}
    response = getattr(api, method)("/api/words/987654", **kwargs)
    assert response.status_code == 404
    assert "не найдено" in response.json()["detail"]


def test_it08_non_numeric_id_returns_422(api):
    assert api.get("/api/words/abc").status_code == 422


# --- Авторизация: 401 и защита ресурсов ----------------------------------------

def test_it09_protected_profile_requires_token_401(api):
    response = api.get("/api/mobile/auth/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert api.post("/api/mobile/auth/logout").status_code == 401


@pytest.mark.parametrize("header", ["Bearer forged-token", "Basic dXNlcjpwYXNz", "Bearer ", "Token abc"])
def test_it10_invalid_token_returns_401_on_every_word_operation(api, header):
    word = add(api)
    headers = {"Authorization": header}
    assert api.get("/api/words", headers=headers).status_code == 401
    assert api.post("/api/words", json={**WORD, "term": "other"}, headers=headers).status_code == 401
    assert api.patch(f"/api/words/{word['id']}", json={"difficulty": 1}, headers=headers).status_code == 401
    assert api.delete(f"/api/words/{word['id']}", headers=headers).status_code == 401
    assert api.get(f"/api/words/{word['id']}").json()["difficulty"] == 4


def test_it11_user_cannot_touch_another_users_word(api):
    alice = register(api, "alice@academy.test")
    bob = register(api, "bob@academy.test")
    word = add(api, headers=alice)
    url = f"/api/words/{word['id']}"
    # Чужая запись неотличима от несуществующей: 404 не раскрывает факт её существования.
    assert api.get(url, headers=bob).status_code == 404
    assert api.patch(url, json={"translation": "взлом"}, headers=bob).status_code == 404
    assert api.delete(url, headers=bob).status_code == 404
    assert api.get("/api/words", headers=bob).json() == []
    assert api.get("/api/words").json() == []  # гость тоже не видит личные слова
    assert api.get(url, headers=alice).json()["translation"] == "устойчивый"


def test_it12_register_login_and_conflict_statuses(api):
    register(api)
    again = api.post("/api/mobile/auth/register",
                     json={"email": "student@academy.test", "password": "Ielts2026", "name": "X"})
    assert again.status_code == 409
    ok = api.post("/api/mobile/auth/login", json={"email": "student@academy.test", "password": "Ielts2026"})
    assert ok.status_code == 200 and ok.json()["token_type"] == "bearer"
    wrong = api.post("/api/mobile/auth/login", json={"email": "student@academy.test", "password": "Wrong2026"})
    assert wrong.status_code == 401


# --- 403: защита основного API от запросов с чужого сайта ------------------------

def test_it13_foreign_origin_write_returns_403(database, tmp_path, monkeypatch):
    import os
    monkeypatch.setattr(os, "environ", os.environ.copy())
    root = tmp_path / "laptop"
    (root / "frontend/dist-local").mkdir(parents=True)
    (root / "frontend/dist-local/index.html").write_text("<main>Academy AI</main>")
    prepare(database, root)
    app = make_app(root)
    try:
        with TestClient(app, base_url=ORIGIN) as client:
            lesson = client.get("/api/lessons").json()[0]
            path = "/api/lessons/" + lesson["slug"] + "/runs"
            body = {"request_id": str(uuid4())}
            assert client.post(path, json=body, headers={"Origin": "https://evil.invalid"}).status_code == 403
            assert client.post(path, json=body).status_code == 403  # нет заголовка Origin
            allowed = client.post(path, json=body, headers={"Origin": ORIGIN, "X-Academy-Request": "1"})
            assert allowed.status_code == 200
    finally:
        app.state.engine.dispose()
