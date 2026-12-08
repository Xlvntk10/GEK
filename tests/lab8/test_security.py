"""ЛР 8, п. 5 — автоматизированные сценарии безопасности.

SEC01 пароли хранятся только как хеш · SEC02 требования к паролю · SEC03 валидация и
SQL-инъекции · SEC04 токены и выход · SEC05 разграничение прав · SEC06 перебор паролей
· SEC07 нет утечки данных в ответах · SEC08 нет паролей/токенов в логах · SEC09 нет
секретов в исходном коде · SEC10 секреты берутся из переменных окружения.
"""
import logging
import re
import subprocess

import pytest
from sqlmodel import Session, select

from app.database.db import ROOT
from app.database.models import AppUser, AuthToken
from app.services import mobile_auth
from tests.lab8.conftest import PASSWORD, WORD, add, register


def test_sec01_password_stored_only_as_salted_scrypt_hash(api, lab_engine):
    register(api, "hash@academy.test")
    register(api, "hash2@academy.test")
    with Session(lab_engine) as session:
        hashes = [u.password_hash for u in session.exec(select(AppUser)).all()]
    assert all(h.startswith("scrypt$") and PASSWORD not in h for h in hashes)
    assert hashes[0] != hashes[1]  # одинаковый пароль, но разная соль
    assert mobile_auth.verify_password(PASSWORD, hashes[0])
    assert not mobile_auth.verify_password("Ielts2027", hashes[0])
    assert not mobile_auth.verify_password(PASSWORD, "plain-text-password")


@pytest.mark.parametrize("password", ["short1", "lettersonly", "1234567890", "", "a" * 7 + "1" * 0])
def test_sec02_weak_passwords_are_rejected(api, password):
    response = api.post("/api/mobile/auth/register",
                        json={"email": "weak@academy.test", "password": password, "name": "Weak"})
    assert response.status_code == 422


@pytest.mark.parametrize("email", ["not-an-email", "a@b", "<script>@x.kz", ""])
def test_sec03_invalid_email_rejected(api, email):
    response = api.post("/api/mobile/auth/register", json={"email": email, "password": PASSWORD, "name": "X"})
    assert response.status_code == 422


@pytest.mark.parametrize("payload", ["' OR '1'='1", "%' --", "\"; DROP TABLE studyword; --", "_"])
def test_sec03_sql_injection_in_search_and_login_is_harmless(api, payload):
    add(api)
    response = api.get("/api/words", params={"search": payload})
    assert response.status_code == 200 and response.json() == []
    login = api.post("/api/mobile/auth/login", json={"email": payload, "password": payload + "12345678"})
    assert login.status_code in (401, 422)
    assert len(api.get("/api/words").json()) == 1  # таблица цела


def test_sec03_extra_and_system_fields_are_rejected(api):
    assert api.post("/api/words", json={**WORD, "owner_id": 1}).status_code == 422
    assert api.post("/api/words", json={**WORD, "is_admin": True}).status_code == 422
    assert api.post("/api/words", json={**WORD, "term": "x" * 81}).status_code == 422


def test_sec04_logout_revokes_token_and_token_hash_only_in_db(api, lab_engine):
    headers = register(api)
    token = headers["Authorization"].split()[1]
    with Session(lab_engine) as session:
        stored = [t.token_hash for t in session.exec(select(AuthToken)).all()]
    assert token not in stored and mobile_auth.token_digest(token) in stored
    assert api.get("/api/mobile/auth/me", headers=headers).status_code == 200
    assert api.post("/api/mobile/auth/logout", headers=headers).status_code == 200
    assert api.get("/api/mobile/auth/me", headers=headers).status_code == 401
    assert api.get("/api/words", headers=headers).status_code == 401


def test_sec04_expired_token_is_rejected(api, lab_engine):
    from datetime import datetime, timedelta, timezone
    headers = register(api)
    with Session(lab_engine) as session:
        for row in session.exec(select(AuthToken)).all():
            row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            session.add(row)
        session.commit()
    assert api.get("/api/mobile/auth/me", headers=headers).status_code == 401


def test_sec05_access_control_between_users(api):
    alice, bob = register(api, "alice@academy.test"), register(api, "bob@academy.test")
    word = add(api, headers=alice)
    for method in ("get", "delete"):
        assert getattr(api, method)(f"/api/words/{word['id']}", headers=bob).status_code == 404
    assert api.get(f"/api/words/{word['id']}", headers=alice).status_code == 200


def test_sec06_bruteforce_is_limited(api):
    register(api)
    codes = [api.post("/api/mobile/auth/login",
                      json={"email": "student@academy.test", "password": f"Wrong{i}234"}).status_code
             for i in range(6)]
    assert codes == [401] * 5 + [429]
    # Даже правильный пароль не принимается, пока действует блокировка.
    assert api.post("/api/mobile/auth/login",
                    json={"email": "student@academy.test", "password": PASSWORD}).status_code == 429


def test_sec07_responses_do_not_leak_password_hash(api):
    response = api.post("/api/mobile/auth/register",
                        json={"email": "leak@academy.test", "password": PASSWORD, "name": "Leak"})
    body = response.text
    assert "password" not in body and "scrypt" not in body
    me = api.get("/api/mobile/auth/me", headers={"Authorization": "Bearer " + response.json()["access_token"]})
    assert set(me.json()) == {"id", "username", "email", "name", "role"}
    assert response.headers["x-content-type-options"] == "nosniff"


def test_sec08_logs_contain_no_passwords_tokens_or_full_emails(api, caplog):
    caplog.set_level(logging.DEBUG)
    headers = register(api, "secret.person@academy.test")
    api.post("/api/mobile/auth/login", json={"email": "secret.person@academy.test", "password": "Wrong2026x"})
    api.post("/api/mobile/auth/login", json={"email": "secret.person@academy.test", "password": PASSWORD})
    log = "\n".join(record.getMessage() for record in caplog.records)
    assert "auth login_failed user=s***@academy.test" in log  # событие записано
    token = headers["Authorization"].split()[1]
    for secret in (PASSWORD, "Wrong2026x", token, "secret.person@"):
        assert secret not in log


SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "Supabase secret": re.compile(r"sb_secret_[A-Za-z0-9_-]{10,}"),
    "AWS key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    "JWT": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "DB URL with password": re.compile(r"postgres(?:ql)?(?:\+\w+)?://[^:\s/]+:([^@\s/]{4,})@"),
}
# Заглушки в примерах и тестах: URL_ENCODED_PASSWORD, [YOUR-DATABASE-PASSWORD], unused.
PLACEHOLDER = re.compile(r"[A-Z0-9_\[\]-]+|unused")


def is_real_secret(kind, match):
    return not (kind == "DB URL with password" and PLACEHOLDER.fullmatch(match.group(1)))


def tracked_text_files():
    try:
        names = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                               capture_output=True, text=True, check=True, encoding="utf-8").stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git недоступен")
    for name in names:
        if name.endswith((".py", ".ts", ".tsx", ".dart", ".yml", ".yaml", ".json", ".toml", ".env.example",
                          ".ini", ".sql", ".kts", ".properties", ".ps1", ".cmd")) and (ROOT / name).is_file():
            yield name, (ROOT / name).read_text(encoding="utf-8", errors="ignore")


def test_sec09_no_secrets_in_source_code():
    findings = [f"{name}: {kind}" for name, content in tracked_text_files()
                for kind, pattern in SECRET_PATTERNS.items()
                for match in pattern.finditer(content) if is_real_secret(kind, match)]
    assert findings == []


def test_sec10_secrets_come_from_environment_and_env_is_ignored():
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in gitignore and "*.db" in gitignore
    accounts = (ROOT / "app/accounts.py").read_text(encoding="utf-8")
    assert 'os.environ.get("SUPABASE_PUBLISHABLE_KEY"' in accounts
    db = (ROOT / "app/database/db.py").read_text(encoding="utf-8")
    assert 'os.environ.get("ACADEMY_DATABASE_URL")' in db
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "REPLACE_ME" in example
