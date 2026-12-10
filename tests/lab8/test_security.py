"""ЛР 8, п. 5 — автоматизированные сценарии безопасности (SEC01–SEC11).

SEC01 пароли хранятся только как хеш · SEC02 требования к паролю · SEC03 валидация и
SQL-инъекции · SEC04 токены и выход · SEC05 разграничение прав по ролям · SEC06 перебор
паролей · SEC07 нет утечки данных в ответах · SEC08 нет паролей/токенов в логах · SEC09 нет
секретов в исходном коде · SEC10 секреты из переменных окружения · SEC11 подмена системных полей.
"""
from datetime import datetime, timedelta, timezone
import logging
import re
import subprocess

import pytest
from sqlmodel import Session, select

from app.database.db import ROOT
from app.database.models import AppUser, AuthToken
from app.services import auth
from tests.conftest import PASSWORD, PROJECT, current_id, score_all


def register(api, email="member@gek.test", password=PASSWORD, name="Тестовый член"):
    response = api.post("/api/auth/register", json={"email": email, "password": password, "name": name})
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_sec01_password_stored_only_as_salted_scrypt_hash(api, engine):
    register(api, "hash@gek.test")
    register(api, "hash2@gek.test")
    with Session(engine) as session:
        hashes = [u.password_hash for u in session.exec(select(AppUser)).all()]
    assert all(h.startswith("scrypt$") and PASSWORD not in h for h in hashes)
    assert hashes[0] != hashes[1]  # одинаковый пароль, но разная соль
    assert auth.verify_password(PASSWORD, hashes[0])
    assert not auth.verify_password("Gek2027pass", hashes[0])
    assert not auth.verify_password(PASSWORD, "plain-text-password")


@pytest.mark.parametrize("password", ["short1", "lettersonly", "1234567890", "", "a" * 129 + "1"])
def test_sec02_weak_passwords_are_rejected(api, password):
    response = api.post("/api/auth/register", json={"email": "weak@gek.test", "password": password, "name": "W"})
    assert response.status_code == 422


@pytest.mark.parametrize("email", ["not-an-email", "a@b", "<script>@x.kz", ""])
def test_sec03_invalid_email_rejected(api, email):
    assert api.post("/api/auth/register", json={"email": email, "password": PASSWORD, "name": "X"}).status_code == 422


@pytest.mark.parametrize("payload", ["' OR '1'='1", "%' --", "\"; DROP TABLE defense; --", "_"])
def test_sec03_sql_injection_in_search_and_login_is_harmless(api, secretary, payload):
    response = api.get("/api/defenses", params={"search": payload}, headers=secretary)
    assert response.status_code == 200 and response.json() == []
    login = api.post("/api/auth/login", json={"login": payload, "password": payload + "12345678"})
    assert login.status_code in (401, 422)
    assert api.get("/api/defenses", headers=secretary).headers["x-total-count"] == "20"  # таблица цела


def test_sec03_html_is_stored_as_text_not_markup(api, secretary, group_id):
    created = api.post("/api/defenses", json={**PROJECT, "group_id": group_id,
                                              "student_name": "<img src=x onerror=alert(1)>"}, headers=secretary)
    assert created.status_code == 201
    # API отдаёт строку как есть в JSON; React и Flutter выводят её текстом, без HTML-разметки.
    assert created.headers["content-type"].startswith("application/json")


def test_sec04_logout_revokes_token_and_token_hash_only_in_db(api, engine):
    headers = register(api)
    token = headers["Authorization"].split()[1]
    with Session(engine) as session:
        stored = [t.token_hash for t in session.exec(select(AuthToken)).all()]
    assert token not in stored and auth.token_digest(token) in stored
    assert api.get("/api/auth/me", headers=headers).status_code == 200
    assert api.post("/api/auth/logout", headers=headers).status_code == 200
    assert api.get("/api/auth/me", headers=headers).status_code == 401
    assert api.get("/api/defenses", headers=headers).status_code == 401


def test_sec04_expired_token_is_rejected(api, engine):
    headers = register(api)
    with Session(engine) as session:
        for row in session.exec(select(AuthToken)).all():
            row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            session.add(row)
        session.commit()
    assert api.get("/api/auth/me", headers=headers).status_code == 401


def test_sec04_password_change_ends_other_sessions(api):
    first = register(api, "change@gek.test")
    second = {"Authorization": "Bearer " + api.post(
        "/api/auth/login", json={"login": "change@gek.test", "password": PASSWORD}).json()["access_token"]}
    wrong = api.patch("/api/auth/me", json={"current_password": "Wrong2026x", "new_password": "Newpass2026"},
                      headers=first)
    assert wrong.status_code == 400
    ok = api.patch("/api/auth/me", json={"current_password": PASSWORD, "new_password": "Newpass2026"}, headers=first)
    assert ok.status_code == 200
    assert api.get("/api/auth/me", headers=first).status_code == 200   # текущая сессия остаётся
    assert api.get("/api/auth/me", headers=second).status_code == 401  # остальные завершены


def test_sec05_role_matrix_is_enforced_by_server(api, engine, group_id, admin, chair, secretary, members):
    defense = current_id(engine, group_id)
    cases = [  # (заголовки, метод, путь, тело, ожидаемый статус)
        (members[0], "post", f"/api/defenses/{defense}/confirm", {"final_grade": 5}, 403),
        (secretary, "post", f"/api/defenses/{defense}/confirm", {"final_grade": 5}, 403),
        (secretary, "put", f"/api/defenses/{defense}/score", {"value": 5}, 403),
        (members[0], "post", f"/api/groups/{group_id}/next", None, 403),
        (chair, "patch", f"/api/defenses/{defense}", {"topic": "Новая тема"}, 403),
        (members[0], "get", "/api/admin/stats", None, 403),
        (chair, "post", f"/api/defenses/{defense}/reopen", None, 403),
        (secretary, "delete", f"/api/groups/{group_id}", None, 403),
    ]
    for headers, method, path, body, expected in cases:
        kwargs = {"json": body} if body is not None else {}
        assert getattr(api, method)(path, headers=headers, **kwargs).status_code == expected, path
    # Член комиссии меняет только свою строку, даже если подставит чужой member_id.
    rows = api.get(f"/api/defenses/{defense}", headers=admin).json()["scores"]
    forged = api.put(f"/api/defenses/{defense}/score", json={"value": 2, "member_id": rows[0]["member_id"]},
                     headers=members[1])
    assert forged.status_code == 403
    assert api.get(f"/api/defenses/{defense}", headers=admin).json()["scored"] == 0


def test_sec06_bruteforce_is_limited(api):
    register(api)
    codes = [api.post("/api/auth/login", json={"login": "member@gek.test", "password": f"Wrong{i}234"}).status_code
             for i in range(6)]
    assert codes == [401] * 5 + [429]
    # Даже правильный пароль не принимается, пока действует блокировка.
    assert api.post("/api/auth/login", json={"login": "member@gek.test", "password": PASSWORD}).status_code == 429


def test_sec07_responses_do_not_leak_password_hash(api, admin):
    response = api.post("/api/auth/register", json={"email": "leak@gek.test", "password": PASSWORD, "name": "Leak"})
    assert "password" not in response.text and "scrypt" not in response.text
    me = api.get("/api/auth/me", headers={"Authorization": "Bearer " + response.json()["access_token"]})
    assert set(me.json()) == {"id", "username", "email", "name", "role", "member_id"}
    users = api.get("/api/admin/users", headers=admin).text
    assert "password" not in users and "scrypt" not in users
    for header, value in (("x-content-type-options", "nosniff"), ("x-frame-options", "DENY"),
                          ("cache-control", "no-store")):
        assert response.headers[header] == value


def test_sec08_logs_contain_no_passwords_tokens_or_full_emails(api, caplog):
    caplog.set_level(logging.DEBUG)
    headers = register(api, "secret.person@gek.test")
    api.post("/api/auth/login", json={"login": "secret.person@gek.test", "password": "Wrong2026x"})
    api.post("/api/auth/login", json={"login": "secret.person@gek.test", "password": PASSWORD})
    log = "\n".join(record.getMessage() for record in caplog.records)
    assert "auth login_failed user=s***@gek.test" in log  # событие записано
    token = headers["Authorization"].split()[1]
    for secret in (PASSWORD, "Wrong2026x", token, "secret.person@"):
        assert secret not in log


SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "AWS key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    "JWT": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "DB URL with password": re.compile(r"postgres(?:ql)?(?:\+\w+)?://[^:\s/]+:([^@\s/]{4,})@"),
    "hard-coded admin password": re.compile(r"GEK_ADMIN_PASSWORD\s*=\s*[\"'][^\"'<]{6,}[\"']"),
}


def tracked_text_files():
    try:
        names = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                               capture_output=True, text=True, check=True, encoding="utf-8").stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git недоступен")
    for name in names:
        if name.endswith((".py", ".ts", ".tsx", ".dart", ".yml", ".yaml", ".json", ".toml", ".env.example",
                          ".ini", ".kts", ".properties", ".ps1", ".cmd")) and (ROOT / name).is_file():
            yield name, (ROOT / name).read_text(encoding="utf-8", errors="ignore")


def test_sec09_no_secrets_in_source_code():
    findings = [f"{name}: {kind}" for name, content in tracked_text_files()
                for kind, pattern in SECRET_PATTERNS.items() if pattern.search(content)]
    assert findings == []


def test_sec10_secrets_come_from_environment_and_env_is_ignored():
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in gitignore and "*.db" in gitignore
    db = (ROOT / "app/database/db.py").read_text(encoding="utf-8")
    assert 'os.environ.get("GEK_DATABASE_URL")' in db
    script = (ROOT / "scripts/create_admin.py").read_text(encoding="utf-8")
    assert 'os.environ.get("GEK_ADMIN_PASSWORD")' in script and "getpass" in script
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert re.search(r"^GEK_ADMIN_PASSWORD=REPLACE_ME$", example, re.M)


def test_sec11_system_fields_cannot_be_forged(api, engine, group_id, secretary, chair, members):
    for field, value in (("status", "done"), ("final_grade", 5), ("protocol_number", 7), ("id", 1)):
        body = {**PROJECT, "group_id": group_id, field: value}
        assert api.post("/api/defenses", json=body, headers=secretary).status_code == 422, field
        assert api.patch("/api/defenses/2", json={field: value}, headers=secretary).status_code == 422, field
    assert api.post("/api/auth/register", json={"email": "role@gek.test", "password": PASSWORD, "name": "R",
                                                "role": "admin"}).status_code == 422
    defense = current_id(engine, group_id)
    score_all(api, defense, chair, members)
    assert api.post(f"/api/defenses/{defense}/confirm", json={"final_grade": 5, "status": "waiting"},
                    headers=chair).status_code == 422
