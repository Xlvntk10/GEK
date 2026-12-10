"""ЛР 3–4: REST API аттестаций и групп — GET, POST, PATCH, DELETE, фильтры, 404, 422."""
import pytest

from tests.conftest import PROJECT, add_defense


def test_list_requires_login(api):
    assert api.get("/api/defenses").status_code == 401
    assert api.get("/api/groups").status_code == 401


def test_get_list_returns_seeded_queue_in_order(api, secretary, group_id):
    response = api.get("/api/defenses", params={"group_id": group_id}, headers=secretary)
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 20 and response.headers["x-total-count"] == "20"
    assert [row["order_no"] for row in rows] == list(range(1, 21))
    assert rows[0]["status"] == "current" and rows[1]["status"] == "waiting"
    assert rows[0]["members_total"] == 5 and rows[0]["scored"] == 0 and rows[0]["average"] is None


def test_get_by_id_and_missing_id(api, secretary):
    first = api.get("/api/defenses/1", headers=secretary)
    assert first.status_code == 200 and first.json()["group_name"] == "ИС-24 А4"
    missing = api.get("/api/defenses/9999", headers=secretary)
    assert missing.status_code == 404 and "9999" in missing.json()["detail"]


def test_post_creates_project_at_end_of_queue(api, secretary, group_id):
    created = add_defense(api, secretary, group_id)
    assert created["order_no"] == 21 and created["status"] == "waiting"
    assert created["assessment_name"] == "Дипломный проект"
    assert api.get(f"/api/defenses/{created['id']}", headers=secretary).json()["student_name"] == PROJECT["student_name"]


def test_post_exam_does_not_need_supervisor_and_reviewer(api, secretary, group_id):
    exam = add_defense(api, secretary, group_id, assessment_type="exam", topic="Базы данных",
                       supervisor="", reviewer="")
    assert exam["assessment_name"] == "Государственный экзамен" and exam["supervisor"] == ""


@pytest.mark.parametrize("changes", [
    {"supervisor": ""},                      # у проекта нет руководителя
    {"student_name": "  "},                  # пустое ФИО
    {"topic": "ab"},                         # слишком короткая тема
    {"assessment_type": "coursework"},       # неизвестный вид аттестации
    {"student_name": "x" * 121},             # длиннее 120 символов
])
def test_post_invalid_data_returns_422(api, secretary, group_id, changes):
    response = api.post("/api/defenses", json={**PROJECT, "group_id": group_id, **changes}, headers=secretary)
    assert response.status_code == 422


def test_post_into_missing_group_returns_404(api, secretary):
    assert api.post("/api/defenses", json={**PROJECT, "group_id": 999}, headers=secretary).status_code == 404


def test_duplicate_student_and_type_returns_409(api, secretary, group_id):
    add_defense(api, secretary, group_id)
    again = api.post("/api/defenses", json={**PROJECT, "group_id": group_id,
                                            "student_name": PROJECT["student_name"].upper()}, headers=secretary)
    assert again.status_code == 409
    # Тот же студент может сдавать ещё и госэкзамен.
    add_defense(api, secretary, group_id, assessment_type="exam", topic="Программирование")


def test_patch_changes_only_given_fields(api, secretary, group_id):
    created = add_defense(api, secretary, group_id)
    response = api.patch(f"/api/defenses/{created['id']}", json={"topic": "Новая тема проекта"}, headers=secretary)
    assert response.status_code == 200
    body = response.json()
    assert body["topic"] == "Новая тема проекта" and body["supervisor"] == PROJECT["supervisor"]
    assert api.patch(f"/api/defenses/{created['id']}", json={}, headers=secretary).status_code == 422
    assert api.patch("/api/defenses/9999", json={"topic": "Тема"}, headers=secretary).status_code == 404


def test_patch_project_without_reviewer_is_rejected(api, secretary, group_id):
    created = add_defense(api, secretary, group_id)
    assert api.patch(f"/api/defenses/{created['id']}", json={"reviewer": ""}, headers=secretary).status_code == 422


def test_delete_returns_204_and_record_disappears(api, secretary, group_id):
    created = add_defense(api, secretary, group_id)
    response = api.delete(f"/api/defenses/{created['id']}", headers=secretary)
    assert response.status_code == 204 and response.content == b""
    assert api.get(f"/api/defenses/{created['id']}", headers=secretary).status_code == 404
    assert api.delete(f"/api/defenses/{created['id']}", headers=secretary).status_code == 404


def test_search_filter_sort_and_pagination(api, secretary, group_id):
    add_defense(api, secretary, group_id, assessment_type="exam", student_name="Экзаменов Ерлан",
                topic="Базы данных", supervisor="", reviewer="")
    by_name = api.get("/api/defenses", params={"search": "кусымбаев"}, headers=secretary).json()
    assert [row["student_name"] for row in by_name] == ["Кусымбаев Алан Талгатулы"]
    by_topic = api.get("/api/defenses", params={"search": "библиотеки"}, headers=secretary).json()
    assert len(by_topic) == 1
    by_supervisor = api.get("/api/defenses", params={"search": "Ахметов"}, headers=secretary)
    assert by_supervisor.headers["x-total-count"] == "4"
    exams = api.get("/api/defenses", params={"assessment_type": "exam"}, headers=secretary).json()
    assert [row["student_name"] for row in exams] == ["Экзаменов Ерлан"]
    current = api.get("/api/defenses", params={"status": "current"}, headers=secretary).json()
    assert len(current) == 1 and current[0]["order_no"] == 1
    names = [row["student_name"] for row in api.get(
        "/api/defenses", params={"sort_by": "student_name", "order": "desc", "limit": 3}, headers=secretary).json()]
    assert names == sorted(names, reverse=True) and len(names) == 3
    page = api.get("/api/defenses", params={"limit": 5, "offset": 18}, headers=secretary)
    assert len(page.json()) == 3 and page.headers["x-total-count"] == "21"


@pytest.mark.parametrize("params", [{"status": "unknown"}, {"limit": 0}, {"sort_by": "password_hash"},
                                    {"min_average": 4.5, "max_average": 3}, {"min_average": 6}])
def test_invalid_query_parameters_return_422(api, secretary, params):
    assert api.get("/api/defenses", params=params, headers=secretary).status_code == 422


def test_groups_crud(api, secretary, admin):
    created = api.post("/api/groups", json={"name": " ИС-24 Б1 ", "specialty": "ИС"}, headers=secretary)
    assert created.status_code == 201
    group = created.json()
    assert group["name"] == "ИС-24 Б1" and group["total"] == 0
    assert api.post("/api/groups", json={"name": "ис-24 б1"}, headers=secretary).status_code == 409
    assert api.post("/api/groups", json={"name": "И"}, headers=secretary).status_code == 422
    renamed = api.patch(f"/api/groups/{group['id']}", json={"name": "ИС-24 Б2"}, headers=secretary)
    assert renamed.status_code == 200 and renamed.json()["name"] == "ИС-24 Б2"
    assert [g["name"] for g in api.get("/api/groups", headers=secretary).json()] == ["ИС-24 А4", "ИС-24 Б2"]
    assert api.delete(f"/api/groups/{group['id']}", headers=secretary).status_code == 403  # только админ
    assert api.delete(f"/api/groups/{group['id']}", headers=admin).status_code == 204
    assert api.get(f"/api/groups/{group['id']}", headers=admin).status_code == 404


def test_first_defense_of_new_group_becomes_current(api, secretary):
    group = api.post("/api/groups", json={"name": "ИС-23 А1"}, headers=secretary).json()
    first = add_defense(api, secretary, group["id"])
    second = add_defense(api, secretary, group["id"], student_name="Второй Студент Группы")
    assert (first["status"], second["status"]) == ("current", "waiting")
    assert api.get(f"/api/groups/{group['id']}", headers=secretary).json()["current_defense_id"] == first["id"]
