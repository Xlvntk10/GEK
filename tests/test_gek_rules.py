"""Правила работы ГЭК: оценивание по ролям, подтверждение итога, очередь, протокол, статистика."""
from tests.conftest import add_defense, current_id, score_all


# --- Оценивание -------------------------------------------------------------------

def test_member_scores_only_own_row_and_average_is_recalculated(api, engine, group_id, chair, members):
    defense = current_id(engine, group_id)
    first = api.put(f"/api/defenses/{defense}/score", json={"value": 5}, headers=members[0]).json()
    assert first["scored"] == 1 and first["average"] == 5.0
    second = api.put(f"/api/defenses/{defense}/score", json={"value": 4}, headers=chair).json()
    assert second["average"] == 4.5 and second["suggested_grade_name"] == "Отлично"
    rows = {row["position"]: row["value"] for row in second["scores"]}
    assert rows == {0: 4, 1: 5, 2: None, 3: None, 4: None}
    # Повторная оценка заменяет прежнюю, а не добавляет вторую строку.
    again = api.put(f"/api/defenses/{defense}/score", json={"value": 3}, headers=members[0]).json()
    assert again["scored"] == 2 and again["average"] == 3.5


def test_member_cannot_change_someone_elses_score(api, engine, group_id, members):
    defense = current_id(engine, group_id)
    other_row = api.get(f"/api/defenses/{defense}", headers=members[0]).json()["scores"][3]["member_id"]
    response = api.put(f"/api/defenses/{defense}/score", json={"value": 2, "member_id": other_row},
                       headers=members[0])
    assert response.status_code == 403


def test_secretary_does_not_vote(api, engine, group_id, secretary):
    defense = current_id(engine, group_id)
    assert api.put(f"/api/defenses/{defense}/score", json={"value": 5}, headers=secretary).status_code == 403


def test_unbound_member_account_cannot_score(api, engine, group_id):
    registered = api.post("/api/auth/register", json={"email": "new@gek.test", "password": "Gek2026pass",
                                                      "name": "Новый член"})
    headers = {"Authorization": "Bearer " + registered.json()["access_token"]}
    response = api.put(f"/api/defenses/{current_id(engine, group_id)}/score", json={"value": 5}, headers=headers)
    assert response.status_code == 403 and "администратор" in response.json()["detail"].lower()


def test_admin_corrects_any_row_with_member_id(api, engine, group_id, admin):
    defense = current_id(engine, group_id)
    card = api.get(f"/api/defenses/{defense}", headers=admin).json()
    assert api.put(f"/api/defenses/{defense}/score", json={"value": 4}, headers=admin).status_code == 422
    row = card["scores"][2]["member_id"]
    response = api.put(f"/api/defenses/{defense}/score", json={"value": 4, "member_id": row}, headers=admin)
    assert response.status_code == 200 and response.json()["scores"][2]["value"] == 4


def test_future_defense_is_closed_for_scoring(api, engine, group_id, members):
    waiting = api.get("/api/defenses", params={"status": "waiting", "limit": 1}, headers=members[0]).json()[0]
    response = api.put(f"/api/defenses/{waiting['id']}/score", json={"value": 5}, headers=members[0])
    assert response.status_code == 409


def test_score_outside_2_to_5_is_rejected(api, engine, group_id, members):
    defense = current_id(engine, group_id)
    for value in (1, 6, 0, "5", None):
        assert api.put(f"/api/defenses/{defense}/score", json={"value": value}, headers=members[0]).status_code == 422


# --- Подтверждение итога ------------------------------------------------------------

def test_chair_confirms_only_after_all_five_scores(api, engine, group_id, chair, members):
    defense = current_id(engine, group_id)
    score_all(api, defense, chair, members[:3], values=(5, 5, 4, 4))  # председатель и трое членов
    early = api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 5}, headers=chair)
    assert early.status_code == 409 and "4 из 5" in early.json()["detail"]
    api.put(f"/api/defenses/{defense}/score", json={"value": 3}, headers=members[0])
    assert api.get(f"/api/defenses/{defense}", headers=chair).json()["scored"] == 4  # изменение, не новая строка
    api.put(f"/api/defenses/{defense}/score", json={"value": 4}, headers=members[3])
    assert api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 4}, headers=chair).status_code == 200


def test_full_confirmation_flow(api, engine, group_id, chair, members, secretary):
    defense = current_id(engine, group_id)
    card = score_all(api, defense, chair, members, values=(5, 4, 4, 3, 4))
    assert card["average"] == 4.0 and card["suggested_grade"] == 4
    assert api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 4}, headers=secretary).status_code == 403
    assert api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 1}, headers=chair).status_code == 422
    # Итог — решение комиссии: может отличаться от округления среднего.
    confirmed = api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 5}, headers=chair)
    assert confirmed.status_code == 200
    body = confirmed.json()
    assert body["status"] == "done" and body["final_grade_name"] == "Отлично" and body["confirmed_at"]
    # После подтверждения оценки закрыты для всех, повторное подтверждение невозможно.
    assert api.put(f"/api/defenses/{defense}/score", json={"value": 2}, headers=members[0]).status_code == 409
    assert api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 4}, headers=chair).status_code == 409
    # Секретарь не исправляет завершённую аттестацию и не удаляет её.
    assert api.patch(f"/api/defenses/{defense}", json={"topic": "Другая тема"}, headers=secretary).status_code == 409
    assert api.delete(f"/api/defenses/{defense}", headers=secretary).status_code == 409


def test_admin_reopens_confirmed_defense(api, engine, group_id, chair, members, admin, secretary):
    defense = current_id(engine, group_id)
    score_all(api, defense, chair, members)
    api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 4}, headers=chair)
    api.post(f"/api/defenses/{defense}/protocol", headers=secretary)
    assert api.post(f"/api/defenses/{defense}/reopen", headers=chair).status_code == 403
    reopened = api.post(f"/api/defenses/{defense}/reopen", headers=admin).json()
    assert reopened["status"] == "skipped" and reopened["final_grade"] is None
    assert reopened["protocol_number"] is None and reopened["scored"] == 5
    assert api.post(f"/api/defenses/{defense}/reopen", headers=admin).status_code == 409


# --- Очередь --------------------------------------------------------------------------

def test_next_skips_unfinished_current_and_returns_to_it_later(api, engine, group_id, secretary, chair, members):
    first = current_id(engine, group_id)
    api.put(f"/api/defenses/{first}/score", json={"value": 5}, headers=members[0])
    second = api.post(f"/api/groups/{group_id}/next", headers=secretary).json()
    assert second["order_no"] == 2 and second["status"] == "current"
    skipped = api.get(f"/api/defenses/{first}", headers=secretary).json()
    assert skipped["status"] == "skipped" and skipped["scored"] == 1
    # К пропущенному можно вернуться: комиссия продолжает оценивание.
    assert api.put(f"/api/defenses/{first}/score", json={"value": 4}, headers=members[1]).status_code == 200
    called = api.post(f"/api/defenses/{first}/call", headers=chair).json()
    assert called["status"] == "current"
    assert api.get(f"/api/defenses/{second['id']}", headers=chair).json()["status"] == "skipped"
    assert api.post(f"/api/groups/{group_id}/next", headers=members[0]).status_code == 403


def test_next_prefers_waiting_then_skipped_and_stops_at_the_end(api, secretary, chair, members):
    group = api.post("/api/groups", json={"name": "ИС-22 А1"}, headers=secretary).json()["id"]
    a = add_defense(api, secretary, group, student_name="Первый Студент")
    b = add_defense(api, secretary, group, student_name="Второй Студент")
    assert api.post(f"/api/groups/{group}/next", headers=secretary).json()["id"] == b["id"]
    assert api.post(f"/api/groups/{group}/next", headers=secretary).json()["id"] == a["id"]  # вернулись к пропущенному
    score_all(api, a["id"], chair, members)
    api.post(f"/api/defenses/{a['id']}/confirm", json={"final_grade": 5}, headers=chair)
    api.post(f"/api/defenses/{b['id']}/call", headers=secretary)
    score_all(api, b["id"], chair, members)
    api.post(f"/api/defenses/{b['id']}/confirm", json={"final_grade": 4}, headers=chair)
    end = api.post(f"/api/groups/{group}/next", headers=secretary)
    assert end.status_code == 409 and "больше нет" in end.json()["detail"]


# --- Протокол ---------------------------------------------------------------------

def test_protocol_draft_before_confirmation_and_official_after(api, engine, group_id, chair, members, secretary):
    defense = current_id(engine, group_id)
    draft = api.get(f"/api/defenses/{defense}/protocol", headers=secretary).json()
    assert draft["draft"] is True and draft["number"] is None and draft["decision"] is None
    assert api.post(f"/api/defenses/{defense}/protocol", headers=secretary).status_code == 409
    score_all(api, defense, chair, members, values=(4, 4, 5, 4, 4))
    api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 4}, headers=chair)
    assert api.post(f"/api/defenses/{defense}/protocol", headers=members[0]).status_code == 403
    issued = api.post(f"/api/defenses/{defense}/protocol", headers=secretary).json()
    assert issued["protocol_number"] == 1
    # Повторное формирование не меняет номер.
    assert api.post(f"/api/defenses/{defense}/protocol", headers=chair).json()["protocol_number"] == 1
    protocol = api.get(f"/api/defenses/{defense}/protocol", headers=members[0]).json()
    assert protocol["draft"] is False and protocol["number"] == 1
    assert protocol["group"] == "ИС-24 А4" and protocol["topic_label"] == "Тема дипломного проекта"
    assert protocol["average"] == 4.2 and protocol["final_grade_name"] == "Хорошо"
    assert protocol["final_grade_name_kz"] == "Жақсы"
    assert "защитил(а) дипломный проект с оценкой «хорошо»" in protocol["decision"]
    assert [s["role"] for s in protocol["signatures"]] == ["Председатель ГЭК"] + ["Член комиссии"] * 4 + ["Секретарь"]


def test_exam_protocol_uses_discipline(api, secretary, chair, members):
    group = api.post("/api/groups", json={"name": "ИС-21 А1"}, headers=secretary).json()["id"]
    exam = add_defense(api, secretary, group, assessment_type="exam", topic="Базы данных", supervisor="", reviewer="")
    score_all(api, exam["id"], chair, members, values=(2, 2, 3, 2, 2))
    api.post(f"/api/defenses/{exam['id']}/confirm", json={"final_grade": 2}, headers=chair)
    protocol = api.get(f"/api/defenses/{exam['id']}/protocol", headers=secretary).json()
    assert protocol["topic_label"] == "Дисциплина" and protocol["supervisor"] is None
    assert "не сдал(а) государственный экзамен" in protocol["decision"]


# --- Статистика, сводка, комиссия --------------------------------------------------

def test_group_statistics(api, engine, group_id, chair, members, secretary):
    for grade, values in ((5, (5, 5, 5, 5, 4)), (3, (3, 3, 4, 3, 3))):
        defense = current_id(engine, group_id)
        score_all(api, defense, chair, members, values=values)
        api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": grade}, headers=chair)
        api.post(f"/api/groups/{group_id}/next", headers=secretary)
    stats = api.get(f"/api/groups/{group_id}/statistics", headers=members[0]).json()
    assert stats["total"] == 20 and stats["completed"] == 2 and stats["remaining"] == 18
    assert stats["progress_percent"] == 10.0
    assert stats["grades"] == {"5": 1, "4": 0, "3": 1, "2": 0}
    assert stats["average_final_grade"] == 4.0
    assert stats["quality_percent"] == 50.0 and stats["success_percent"] == 100.0
    assert stats["per_member"][0]["scores"] == 2 and stats["per_member"][0]["average"] == 4.0
    assert len(stats["ledger"]) == 20 and stats["ledger"][0]["final_grade_name"] == "Отлично"


def test_overview_shows_what_waits_for_current_user(api, engine, group_id, chair, members):
    defense = current_id(engine, group_id)
    mine = api.get("/api/overview", headers=members[0]).json()
    assert mine["role_name"] == "член комиссии" and [d["id"] for d in mine["awaiting_my_score"]] == [defense]
    score_all(api, defense, chair, members)
    after = api.get("/api/overview", headers=chair).json()
    assert after["awaiting_my_score"] == [] and [d["id"] for d in after["ready_to_confirm"]] == [defense]
    assert after["current"][0]["scored"] == 5


def test_commission_is_edited_only_by_admin(api, admin, secretary):
    names = [{"full_name": name} for name in ("Садыков Р. А.", "Омарова Д. К.", "Сулейменов Е. Н.",
                                              "Ибраева К. С.", "Ахметов М. Б.")]
    body = {"members": names, "secretary_name": "Секретарёва С. С.", "session_date": "2027-06-15"}
    assert api.patch("/api/commission", json=body, headers=secretary).status_code == 403
    assert api.patch("/api/commission", json={"members": names[:4]}, headers=admin).status_code == 422
    updated = api.patch("/api/commission", json=body, headers=admin).json()
    assert updated["members"][0]["full_name"] == "Садыков Р. А." and updated["session_date"] == "2027-06-15"
    assert api.get("/api/commission", headers=secretary).json()["secretary_name"] == "Секретарёва С. С."


def test_admin_can_bind_registered_account_to_commission_member(api, engine, group_id, admin):
    registered = api.post("/api/auth/register", json={"email": "m5@gek.test", "password": "Gek2026pass",
                                                      "name": "Член пятый"}).json()
    commission = api.get("/api/commission", headers=admin).json()["members"]
    bound = api.patch(f"/api/admin/users/{registered['user']['id']}",
                      json={"member_id": commission[4]["id"]}, headers=admin)
    assert bound.status_code == 200 and bound.json()["member_name"] == commission[4]["full_name"]
    # Права читаются из базы на каждом запросе: тот же токен сразу получает доступ к своей строке.
    headers = {"Authorization": "Bearer " + registered["access_token"]}
    card = api.put(f"/api/defenses/{current_id(engine, group_id)}/score", json={"value": 5}, headers=headers)
    assert card.status_code == 200 and card.json()["scores"][4]["value"] == 5
