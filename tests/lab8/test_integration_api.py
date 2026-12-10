"""ЛР 8, п. 2 — интеграционное тестирование REST API АРМ ГЭК (IT01–IT13).

Запросы проходят весь путь: HTTP → FastAPI → проверка токена и роли → SQLModel → SQLite
(временная тестовая база) → JSON-ответ. Проверяются методы GET, POST, PUT, PATCH, DELETE
и статусы 200, 201, 204, 400, 401, 403, 404, 409, 422.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import PASSWORD, PROJECT, add_defense, current_id, score_all


def test_it01_full_crud_cycle_get_post_patch_delete(api, secretary, group_id):
    created = api.post("/api/defenses", json={**PROJECT, "group_id": group_id}, headers=secretary)
    assert created.status_code == 201
    defense_id = created.json()["id"]
    assert api.get(f"/api/defenses/{defense_id}", headers=secretary).status_code == 200
    patched = api.patch(f"/api/defenses/{defense_id}", json={"reviewer": "Е. Ж. Новый"}, headers=secretary)
    assert patched.status_code == 200 and patched.json()["reviewer"] == "Е. Ж. Новый"
    assert api.delete(f"/api/defenses/{defense_id}", headers=secretary).status_code == 204
    assert api.get(f"/api/defenses/{defense_id}", headers=secretary).status_code == 404


def test_it02_list_supports_search_filter_sort_and_total_header(api, secretary, group_id):
    response = api.get("/api/defenses", params={"group_id": group_id, "search": "система", "status": "waiting",
                                                "sort_by": "student_name", "order": "asc", "limit": 5},
                       headers=secretary)
    assert response.status_code == 200
    rows = response.json()
    assert 0 < len(rows) <= 5 and int(response.headers["x-total-count"]) >= len(rows)
    assert all("система" in row["topic"].lower() and row["status"] == "waiting" for row in rows)
    assert [r["student_name"] for r in rows] == sorted(r["student_name"] for r in rows)


@pytest.mark.parametrize("body", [{}, {"group_id": 1}, {"group_id": 1, "student_name": "", "topic": ""}])
def test_it03_empty_data_returns_422_and_nothing_is_saved(api, secretary, body):
    assert api.post("/api/defenses", json=body, headers=secretary).status_code == 422
    assert api.get("/api/defenses", headers=secretary).headers["x-total-count"] == "20"


@pytest.mark.parametrize("raw", ['{"student_name": ', "not json", '{"group_id": 1,}'])
def test_it04_malformed_json_returns_400(api, secretary, raw):
    response = api.post("/api/defenses", content=raw,
                        headers={**secretary, "Content-Type": "application/json"})
    assert response.status_code == 400 and response.json()["detail"] == "Некорректный JSON в теле запроса"


def test_it05_malformed_json_on_patch_score_and_login_returns_400(api, secretary, members, engine, group_id):
    json_header = {"Content-Type": "application/json"}
    assert api.patch("/api/defenses/1", content="{", headers={**secretary, **json_header}).status_code == 400
    assert api.put(f"/api/defenses/{current_id(engine, group_id)}/score", content="{value: 5}",
                   headers={**members[0], **json_header}).status_code == 400
    assert api.post("/api/auth/login", content="{", headers=json_header).status_code == 400


def test_it06_empty_patch_returns_422(api, secretary):
    assert api.patch("/api/defenses/1", json={}, headers=secretary).status_code == 422
    assert api.patch("/api/groups/1", json={}, headers=secretary).status_code == 422


@pytest.mark.parametrize("method,path", [("get", "/api/defenses/999"), ("delete", "/api/defenses/999"),
                                         ("get", "/api/groups/999"), ("get", "/api/defenses/999/protocol"),
                                         ("post", "/api/defenses/999/call")])
def test_it07_missing_record_returns_404(api, admin, method, path):
    assert getattr(api, method)(path, headers=admin).status_code == 404


def test_it08_non_numeric_id_returns_422(api, admin):
    assert api.get("/api/defenses/abc", headers=admin).status_code == 422
    assert api.get("/api/groups/1.5", headers=admin).status_code == 422


def test_it09_protected_endpoints_require_token_401(api):
    for path in ("/api/auth/me", "/api/defenses", "/api/groups", "/api/overview", "/api/commission"):
        response = api.get(path)
        assert response.status_code == 401 and response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("header", ["Bearer wrong-token", "Basic abc", "Bearer ", "Token x"])
def test_it10_invalid_token_returns_401_on_every_operation(api, header):
    headers = {"Authorization": header}
    assert api.get("/api/defenses", headers=headers).status_code == 401
    assert api.post("/api/defenses", json={**PROJECT, "group_id": 1}, headers=headers).status_code == 401
    assert api.put("/api/defenses/1/score", json={"value": 5}, headers=headers).status_code == 401
    assert api.delete("/api/defenses/1", headers=headers).status_code == 401


def test_it11_role_without_rights_gets_403(api, members, chair, secretary, group_id):
    member = members[0]
    assert api.post("/api/defenses", json={**PROJECT, "group_id": group_id}, headers=member).status_code == 403
    assert api.post("/api/defenses", json={**PROJECT, "group_id": group_id}, headers=chair).status_code == 403
    assert api.delete("/api/defenses/2", headers=member).status_code == 403
    assert api.post("/api/groups", json={"name": "Чужая"}, headers=member).status_code == 403
    assert api.get("/api/admin/users", headers=secretary).status_code == 403
    assert api.patch("/api/commission", json={"secretary_name": "Кто-то"}, headers=chair).status_code == 403


def test_it12_register_login_and_conflict_statuses(api):
    body = {"email": "secretary2@gek.test", "password": PASSWORD, "name": "Секретарь Два"}
    registered = api.post("/api/auth/register", json=body)
    assert registered.status_code == 201 and registered.json()["user"]["role"] == "member"
    assert api.post("/api/auth/register", json=body).status_code == 409
    ok = api.post("/api/auth/login", json={"login": "secretary2@gek.test", "password": PASSWORD})
    assert ok.status_code == 200 and ok.json()["token_type"] == "bearer"
    assert api.post("/api/auth/login", json={"login": "secretary2@gek.test", "password": "Wrong2026x"}).status_code == 401


def test_it13_foreign_origin_write_returns_403(engine, secretary, group_id):
    with TestClient(create_app(engine)) as client:
        evil = client.post("/api/defenses", json={**PROJECT, "group_id": group_id},
                           headers={**secretary, "Origin": "https://evil.invalid"})
        assert evil.status_code == 403 and evil.json()["detail"] == "Недопустимый источник запроса"
        own = client.post("/api/defenses", json={**PROJECT, "group_id": group_id},
                          headers={**secretary, "Origin": "http://127.0.0.1:8017"})
        assert own.status_code == 201
        # Мобильное приложение не передаёт Origin — запрос проходит по токену.
        assert add_defense(client, secretary, group_id, student_name="Мобильный Клиент")["id"] > 0
        # GET с чужого сайта не изменяет данные и не блокируется (CORS не отдаст ответ браузеру).
        assert client.get("/api/groups", headers={**secretary, "Origin": "https://evil.invalid"}).status_code == 200


def test_it14_complete_defense_scenario_through_api(api, engine, group_id, chair, members, secretary):
    """Сквозной сценарий заседания: оценки → итог → протокол → следующий → статистика."""
    defense = current_id(engine, group_id)
    score_all(api, defense, chair, members, values=(5, 5, 5, 4, 5))
    assert api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 5}, headers=chair).status_code == 200
    assert api.post(f"/api/defenses/{defense}/protocol", headers=secretary).json()["protocol_number"] == 1
    assert api.post(f"/api/groups/{group_id}/next", headers=secretary).json()["order_no"] == 2
    stats = api.get(f"/api/groups/{group_id}/statistics", headers=secretary).json()
    assert stats["completed"] == 1 and stats["protocols"] == 1 and stats["grades"]["5"] == 1
