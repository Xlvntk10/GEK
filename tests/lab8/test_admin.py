"""Роли, вход по логину и панель администратора (AD01–AD12).

Тестовые учётные записи вымышленные и создаются во временной lab.db.
"""
import sqlite3

from sqlmodel import Session

from app.database.db import init_lab_db, make_engine
from app.database.models import AppUser
from app.services import learning_stats
from scripts.create_admin import ensure_admin
from tests.lab8.conftest import PASSWORD, add, register

ADMIN_PASSWORD = "Admin2026"


def admin_headers(api, lab_engine):
    ensure_admin(lab_engine, "boss", "Тестовый администратор", "boss@academy.test", ADMIN_PASSWORD)
    response = api.post("/api/mobile/auth/login", json={"login": "boss", "password": ADMIN_PASSWORD})
    assert response.status_code == 200, response.text
    assert response.json()["user"]["role"] == "admin"
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_ad01_register_with_username_and_login_by_username(api):
    response = api.post("/api/mobile/auth/register", json={
        "username": "Aruzhan", "email": "aru@academy.test", "password": PASSWORD, "name": "Аружан"})
    assert response.status_code == 201
    assert response.json()["user"] == {"id": 1, "username": "aruzhan", "email": "aru@academy.test",
                                       "name": "Аружан", "role": "user"}
    by_login = api.post("/api/mobile/auth/login", json={"login": "ARUZHAN", "password": PASSWORD})
    by_email = api.post("/api/mobile/auth/login", json={"login": "aru@academy.test", "password": PASSWORD})
    assert by_login.status_code == 200 and by_email.status_code == 200


def test_ad02_username_generated_from_email_and_unique(api):
    register(api, email="student@academy.test")
    second = api.post("/api/mobile/auth/register", json={"email": "student@other.test", "password": PASSWORD, "name": "B"})
    assert second.json()["user"]["username"] == "student2"
    taken = api.post("/api/mobile/auth/register", json={
        "username": "student", "email": "x@academy.test", "password": PASSWORD, "name": "C"})
    assert taken.status_code == 409


def test_ad03_registration_cannot_choose_role(api):
    response = api.post("/api/mobile/auth/register", json={
        "email": "hacker@academy.test", "password": PASSWORD, "name": "H", "role": "admin"})
    assert response.status_code == 422  # лишнее поле запрещено (extra=forbid)


def test_ad04_invalid_login_format_and_wrong_password(api):
    register(api)
    assert api.post("/api/mobile/auth/login", json={"login": "a b", "password": PASSWORD}).status_code == 422
    assert api.post("/api/mobile/auth/login", json={"password": PASSWORD}).status_code == 422
    wrong = api.post("/api/mobile/auth/login", json={"login": "student", "password": "Wrong2026"})
    assert wrong.status_code == 401 and wrong.json()["detail"] == "Неверный логин или пароль"


def test_ad05_user_cannot_open_admin_panel(api):
    headers = register(api)
    assert api.get("/api/admin/stats").status_code == 401
    assert api.get("/api/admin/stats", headers=headers).status_code == 403
    assert api.get("/api/admin/users", headers=headers).status_code == 403
    assert api.delete("/api/admin/users/1", headers=headers).status_code == 403


def test_ad06_admin_lists_users_and_statistics_from_database(api, lab_engine):
    user = register(api)
    add(api, user)
    second = add(api, user, term="meticulous")
    api.patch(f"/api/words/{second['id']}", json={"is_learned": True}, headers=user)
    headers = admin_headers(api, lab_engine)
    users = api.get("/api/admin/users", headers=headers).json()
    student = next(u for u in users if u["username"] == "student")
    assert (student["words"], student["learned"], student["learned_percent"]) == (2, 1, 50.0)
    assert "password_hash" not in student
    stats = api.get("/api/admin/stats", headers=headers).json()
    assert stats["users"]["total"] == 2 and stats["users"]["admins"] == 1 and stats["users"]["regular"] == 1
    assert stats["words"]["total"] == 2 and stats["words"]["learned"] == 1 and stats["words"]["learned_percent"] == 50.0
    assert stats["sessions"]["active"] >= 2 and len(stats["registrations"]) == 14
    assert api.get("/api/admin/users", params={"search": "stud"}, headers=headers).json()[0]["username"] == "student"
    assert [u["username"] for u in api.get("/api/admin/users", params={"role": "admin"}, headers=headers).json()] == ["boss"]


def test_ad07_admin_creates_promotes_and_deletes_user(api, lab_engine):
    headers = admin_headers(api, lab_engine)
    created = api.post("/api/admin/users", headers=headers, json={
        "username": "teacher", "email": "teacher@academy.test", "name": "Учитель", "password": PASSWORD})
    assert created.status_code == 201 and created.json()["role"] == "user"
    uid = created.json()["id"]
    promoted = api.patch(f"/api/admin/users/{uid}", json={"role": "admin"}, headers=headers)
    assert promoted.json()["role"] == "admin"
    assert api.post("/api/admin/users", headers=headers, json={
        "username": "teacher", "email": "t2@academy.test", "name": "У", "password": PASSWORD}).status_code == 409
    assert api.delete(f"/api/admin/users/{uid}", headers=headers).status_code == 204
    assert api.delete(f"/api/admin/users/{uid}", headers=headers).status_code == 404


def test_ad08_blocked_user_cannot_login_and_loses_sessions(api, lab_engine):
    user = register(api)
    headers = admin_headers(api, lab_engine)
    uid = api.get("/api/mobile/auth/me", headers=user).json()["id"]
    assert api.patch(f"/api/admin/users/{uid}", json={"is_active": False}, headers=headers).json()["is_active"] is False
    assert api.get("/api/words", headers=user).status_code == 401  # старый токен отозван
    blocked = api.post("/api/mobile/auth/login", json={"login": "student", "password": PASSWORD})
    assert blocked.status_code == 403
    api.patch(f"/api/admin/users/{uid}", json={"is_active": True}, headers=headers)
    assert api.post("/api/mobile/auth/login", json={"login": "student", "password": PASSWORD}).status_code == 200


def test_ad09_admin_cannot_lock_themselves_out(api, lab_engine):
    headers = admin_headers(api, lab_engine)
    me = api.get("/api/mobile/auth/me", headers=headers).json()["id"]
    assert api.patch(f"/api/admin/users/{me}", json={"role": "user"}, headers=headers).status_code == 409
    assert api.patch(f"/api/admin/users/{me}", json={"is_active": False}, headers=headers).status_code == 409
    assert api.delete(f"/api/admin/users/{me}", headers=headers).status_code == 409
    assert api.patch(f"/api/admin/users/{me}", json={"role": "owner"}, headers=headers).status_code == 422


def test_ad10_create_admin_script_stores_only_hash(lab_engine):
    user, created = ensure_admin(lab_engine, "alan", "Тестовый админ", "alan@academy.local", ADMIN_PASSWORD)
    again, created_again = ensure_admin(lab_engine, "alan", "Тестовый админ", "alan@academy.local", ADMIN_PASSWORD)
    assert created and not created_again and user.id == again.id
    with Session(lab_engine) as session:
        stored = session.get(AppUser, user.id)
        assert stored.role == "admin" and stored.password_hash.startswith("scrypt$")
        assert ADMIN_PASSWORD not in stored.password_hash


def test_ad11_old_lab_db_is_upgraded_without_data_loss(tmp_path):
    path = tmp_path / "old-lab.db"
    with sqlite3.connect(path) as db:  # схема lab.db до добавления ролей
        db.execute("CREATE TABLE appuser (id INTEGER PRIMARY KEY, email VARCHAR(254) NOT NULL UNIQUE, "
                   "name VARCHAR(40) NOT NULL, password_hash VARCHAR NOT NULL, created_at DATETIME NOT NULL)")
        db.execute("INSERT INTO appuser VALUES (1, 'old@academy.test', 'Old', 'scrypt$00$00', '2026-12-01 10:00:00')")
    engine = make_engine("sqlite:///" + path.as_posix())
    init_lab_db(engine)
    with Session(engine) as session:
        old = session.get(AppUser, 1)
        assert (old.email, old.role, old.is_active, old.username) == ("old@academy.test", "user", True, None)
    engine.dispose()


def test_ad12_learning_formulas():
    assert learning_stats.percent(1, 3) == 33.3 and learning_stats.percent(0, 0) is None
    answers = learning_stats.answer_stats(correct=7, total=10)
    assert answers == dict(answers=10, correct=7, incorrect=3, correct_percent=70.0, incorrect_percent=30.0)
    assert learning_stats.task_success(completed=3, overdue=1)["success_percent"] == 75.0
    srs = learning_stats.srs_stats(total_cards=10, boxes=[5, 5, 2], reviews=8, correct_reviews=6)
    assert (srs["learned"], srs["remaining"], srs["learned_percent"], srs["review_accuracy"]) == (2, 8, 20.0, 75.0)
    assert learning_stats.word_stats([])["learned_percent"] == 0.0
