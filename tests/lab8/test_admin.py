"""Роли, вход по логину и панель администратора (AD01–AD12)."""
from sqlmodel import Session, select

from app.database.models import AppUser
from app.services import auth
from scripts.create_admin import ensure_admin
from tests.conftest import PASSWORD, current_id, score_all


def login(api, login_value, password=PASSWORD):
    return api.post("/api/auth/login", json={"login": login_value, "password": password})


def bearer(response):
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def member_ids(api, headers):
    return [m["id"] for m in api.get("/api/commission", headers=headers).json()["members"]]


def test_ad01_register_with_username_and_login_by_username(api):
    response = api.post("/api/auth/register", json={"username": "zharaskhan", "email": "zh@gek.test",
                                                    "password": PASSWORD, "name": "Жарасхан Н. Ж."})
    assert response.status_code == 201 and response.json()["user"]["username"] == "zharaskhan"
    assert login(api, "ZharasKhan").status_code == 200  # логин без учёта регистра
    assert login(api, "zh@gek.test").status_code == 200


def test_ad02_username_generated_from_email_and_unique(api):
    first = api.post("/api/auth/register", json={"email": "sec@gek.test", "password": PASSWORD, "name": "А"})
    second = api.post("/api/auth/register", json={"email": "sec@other.test", "password": PASSWORD, "name": "Б"})
    assert first.json()["user"]["username"] == "sec" and second.json()["user"]["username"] == "sec2"


def test_ad03_registration_cannot_choose_role_or_member(api):
    for extra in ({"role": "admin"}, {"member_id": 1}):
        body = {"email": "x@gek.test", "password": PASSWORD, "name": "X", **extra}
        assert api.post("/api/auth/register", json=body).status_code == 422
    user = api.post("/api/auth/register", json={"email": "x@gek.test", "password": PASSWORD, "name": "X"}).json()
    assert user["user"]["role"] == "member" and user["user"]["member_id"] is None


def test_ad04_invalid_login_format_and_wrong_password(api):
    assert api.post("/api/auth/login", json={"login": "a b", "password": PASSWORD}).status_code == 422
    assert api.post("/api/auth/login", json={"login": "nobody", "password": PASSWORD}).status_code == 401


def test_ad05_non_admin_roles_cannot_open_admin_panel(api, chair, secretary, members):
    for headers in (chair, secretary, members[0]):
        assert api.get("/api/admin/users", headers=headers).status_code == 403
        assert api.get("/api/admin/stats", headers=headers).status_code == 403


def test_ad06_admin_lists_users_and_statistics_from_database(api, engine, group_id, admin, chair, members):
    score_all(api, current_id(engine, group_id), chair, members)
    users = api.get("/api/admin/users", headers=admin).json()
    assert {u["role"] for u in users} == {"admin", "chair", "member"}
    chair_row = next(u for u in users if u["role"] == "chair")
    assert chair_row["member_name"] == "Ахметова С. Б." and chair_row["scores_given"] == 1
    assert [u["username"] for u in api.get("/api/admin/users", params={"role": "member"}, headers=admin).json()] \
        == ["member1", "member2", "member3", "member4"]
    stats = api.get("/api/admin/stats", headers=admin).json()
    assert stats["users"]["total"] == 6 and stats["users"]["by_role"]["member"] == 4
    assert stats["defenses"]["total"] == 20 and stats["defenses"]["groups"] == 1
    assert stats["sessions"]["active"] == 6


def test_ad07_admin_creates_binds_and_deletes_accounts(api, admin):
    ids = member_ids(api, admin)
    chair = api.post("/api/admin/users", json={"username": "chairman", "email": "chair@gek.test", "name": "Председатель",
                                               "password": PASSWORD, "role": "chair", "member_id": ids[0]},
                     headers=admin)
    assert chair.status_code == 201 and chair.json()["role_name"] == "председатель ГЭК"
    wrong_place = api.post("/api/admin/users", json={"username": "m1", "email": "m1@gek.test", "name": "Член",
                                                     "password": PASSWORD, "role": "member", "member_id": ids[0]},
                           headers=admin)
    assert wrong_place.status_code == 422  # член комиссии не может занять строку председателя
    secretary = api.post("/api/admin/users", json={"username": "secretary", "email": "s@gek.test", "name": "Секретарь",
                                                   "password": PASSWORD, "role": "secretary"}, headers=admin)
    assert secretary.status_code == 201 and secretary.json()["member_id"] is None
    assert login(api, "secretary").status_code == 200
    assert api.delete(f"/api/admin/users/{secretary.json()['id']}", headers=admin).status_code == 204
    assert login(api, "secretary").status_code == 401


def test_ad08_one_account_per_commission_member(api, admin):
    ids = member_ids(api, admin)
    body = {"email": "a@gek.test", "username": "aaa", "name": "А", "password": PASSWORD, "role": "member",
            "member_id": ids[1]}
    assert api.post("/api/admin/users", json=body, headers=admin).status_code == 201
    again = api.post("/api/admin/users", json={**body, "email": "b@gek.test", "username": "bbb"}, headers=admin)
    assert again.status_code == 409


def test_ad09_blocked_user_cannot_login_and_loses_sessions(api, admin):
    created = api.post("/api/admin/users", json={"username": "blocked", "email": "b@gek.test", "name": "Б",
                                                 "password": PASSWORD, "role": "secretary"}, headers=admin).json()
    headers = bearer(login(api, "blocked"))
    blocked = api.patch(f"/api/admin/users/{created['id']}", json={"is_active": False}, headers=admin)
    assert blocked.status_code == 200 and blocked.json()["is_active"] is False
    assert api.get("/api/auth/me", headers=headers).status_code == 401
    assert login(api, "blocked").status_code == 403


def test_ad10_admin_cannot_lock_themselves_out(api, engine, admin):
    with Session(engine) as session:
        admin_id = session.exec(select(AppUser.id).where(AppUser.role == "admin")).one()
    for change in ({"role": "secretary"}, {"is_active": False}):
        assert api.patch(f"/api/admin/users/{admin_id}", json=change, headers=admin).status_code == 409
    assert api.delete(f"/api/admin/users/{admin_id}", headers=admin).status_code == 409


def test_ad11_role_change_and_password_reset_end_sessions(api, admin):
    created = api.post("/api/admin/users", json={"username": "promote", "email": "p@gek.test", "name": "П",
                                                 "password": PASSWORD, "role": "secretary"}, headers=admin).json()
    headers = bearer(login(api, "promote"))
    reset = api.patch(f"/api/admin/users/{created['id']}", json={"password": "Reset2026pass"}, headers=admin)
    assert reset.status_code == 200 and api.get("/api/auth/me", headers=headers).status_code == 401
    assert login(api, "promote", "Reset2026pass").status_code == 200


def test_ad12_create_admin_script_stores_only_hash(engine):
    user, created = ensure_admin(engine, "alan", "Кусымбаев Алан", "alan@gek.local", "Admin2026pass")
    assert created and user.role == "admin"
    assert user.password_hash.startswith("scrypt$") and "Admin2026pass" not in user.password_hash
    assert auth.verify_password("Admin2026pass", user.password_hash)
    again, created_again = ensure_admin(engine, "alan", "Кусымбаев Алан", "alan@gek.local", "Other2026pass")
    assert not created_again and again.id == user.id and auth.verify_password("Other2026pass", again.password_hash)
