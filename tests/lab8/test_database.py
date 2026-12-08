"""ЛР 8, п. 3 — тестирование базы данных.

Используется отдельная временная тестовая база (tmp_path), а не рабочие database.db
и lab.db: последний тест это явно проверяет. Ограничения проверяются на уровне
самой СУБД (UNIQUE, NOT NULL, FOREIGN KEY), а транзакции — через commit/rollback.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.database.db import ROOT, init_lab_db
from app.database.models import AppUser, AuthToken, StudyWord
from tests.lab8.conftest import WORD, add


@pytest.fixture
def db(lab_engine):
    init_lab_db(lab_engine)
    with Session(lab_engine) as session:
        yield session


def make_user(session, email="db@academy.test"):
    user = AppUser(email=email, name="DB", password_hash="scrypt$00$00")
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def test_db01_connection_and_tables_exist(lab_engine):
    init_lab_db(lab_engine)
    with lab_engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar() == 1
        tables = {row[0] for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))}
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1
    assert {"appuser", "authtoken", "studyword"} <= tables


def test_db02_create_read_update_delete(db):
    word = StudyWord(term="coherent", translation="связный", level="B2")
    db.add(word)
    db.commit()
    db.refresh(word)
    assert word.id is not None

    loaded = db.exec(select(StudyWord).where(StudyWord.term == "coherent")).one()
    assert loaded.translation == "связный"

    loaded.translation = "последовательный"
    db.add(loaded)
    db.commit()
    db.expire_all()
    assert db.get(StudyWord, word.id).translation == "последовательный"

    db.delete(loaded)
    db.commit()
    assert db.get(StudyWord, word.id) is None


def test_db03_unique_owner_term_constraint(db):
    user = make_user(db)
    db.add(StudyWord(owner_id=user.id, term="cohesion", translation="a"))
    db.commit()
    db.add(StudyWord(owner_id=user.id, term="cohesion", translation="b"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    assert len(db.exec(select(StudyWord)).all()) == 1


def test_db04_not_null_constraint(lab_engine):
    init_lab_db(lab_engine)
    with lab_engine.connect() as connection, pytest.raises(IntegrityError):
        connection.execute(text("INSERT INTO studyword (term, translation, example, skill, level, difficulty, "
                                "is_learned, created_at, updated_at) VALUES (NULL, 'x', '', 'reading', 'B1', 3, 0, "
                                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"))


def test_db05_foreign_key_rejects_unknown_owner(db):
    db.add(StudyWord(owner_id=999_999, term="orphan", translation="сирота"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    assert db.exec(select(StudyWord)).all() == []


def test_db06_cascade_delete_keeps_integrity(db):
    user = make_user(db)
    db.add(StudyWord(owner_id=user.id, term="a1", translation="x"))
    now = datetime.now(timezone.utc)
    db.add(AuthToken(token_hash="h" * 64, user_id=user.id, created_at=now, expires_at=now + timedelta(days=1)))
    db.commit()
    db.delete(user)
    db.commit()
    assert db.exec(select(StudyWord)).all() == []
    assert db.exec(select(AuthToken)).all() == []


def test_db07_transaction_rollback_on_error_discards_all_changes(db):
    """Две записи в одной транзакции: вторая нарушает UNIQUE — откатываются обе."""
    user = make_user(db)
    db.add(StudyWord(owner_id=user.id, term="exists", translation="есть"))
    db.commit()
    try:
        db.add(StudyWord(owner_id=user.id, term="fresh", translation="новое"))
        db.add(StudyWord(owner_id=user.id, term="exists", translation="дубликат"))
        db.commit()
    except IntegrityError:
        db.rollback()
    terms = sorted(w.term for w in db.exec(select(StudyWord)).all())
    assert terms == ["exists"]  # «fresh» тоже откатилось — атомарность


def test_db08_explicit_transaction_commit_and_rollback(lab_engine):
    init_lab_db(lab_engine)
    with Session(lab_engine) as session:
        with session.begin():
            session.add(StudyWord(term="committed", translation="сохранено"))
        with pytest.raises(RuntimeError):
            with session.begin():
                session.add(StudyWord(term="rolled-back", translation="откат"))
                session.flush()  # запись уже отправлена в БД внутри транзакции
                raise RuntimeError("сбой посреди транзакции")
    with Session(lab_engine) as check:
        assert [w.term for w in check.exec(select(StudyWord)).all()] == ["committed"]


def test_db09_api_rolls_back_failed_write_and_stays_usable(api):
    add(api)
    assert api.post("/api/words", json={**WORD, "term": "RESILIENT"}).status_code == 409
    second = add(api, term="robust")
    assert second["id"] > 0
    assert sorted(w["term"] for w in api.get("/api/words").json()) == ["resilient", "robust"]


def test_db10_api_data_persists_between_app_restarts(database, lab_engine):
    from fastapi.testclient import TestClient
    from app.database.db import make_engine
    from app.main import create_app
    engine = make_engine("sqlite:///" + database.as_posix())
    try:
        with TestClient(create_app(engine, lab_engine=lab_engine)) as first:
            word_id = add(first)["id"]
        with TestClient(create_app(engine, lab_engine=lab_engine)) as restarted:
            assert restarted.get(f"/api/words/{word_id}").status_code == 200
    finally:
        engine.dispose()


def test_db11_tests_use_isolated_database_not_real_data(lab_engine, database, tmp_path):
    tested = Path(lab_engine.url.database).resolve()
    assert tmp_path.resolve() in tested.parents
    assert tested != (ROOT / "lab.db").resolve()
    assert database.resolve() != (ROOT / "database.db").resolve()


def test_db12_connection_pool_covers_api_threadpool(lab_engine):
    """BUG11 (найден Locust, 100 VU): пул 5 + 10 соединений < 40 потоков FastAPI → TimeoutError/500."""
    pool = lab_engine.pool
    threads = 40  # пул потоков anyio, в котором FastAPI выполняет sync-обработчики
    assert pool.size() + pool._max_overflow >= threads


def test_db13_login_releases_connection_before_password_check(api, lab_engine, monkeypatch):
    """Во время медленной проверки scrypt соединение с БД уже возвращено в пул."""
    from app.services import mobile_auth
    from tests.lab8.conftest import register as do_register
    do_register(api)
    seen = []
    original = mobile_auth.verify_password

    def spy(password, stored):
        seen.append(lab_engine.pool.checkedout())
        return original(password, stored)

    monkeypatch.setattr("app.services.mobile_auth.verify_password", spy)
    response = api.post("/api/mobile/auth/login", json={"email": "student@academy.test", "password": "Ielts2026"})
    assert response.status_code == 200
    assert seen == [0]


def test_db14_token_check_releases_connection_before_handler(api, lab_engine, monkeypatch):
    """BUG15 (150 VU): после проверки токена соединение возвращено в пул до запуска обработчика."""
    from tests.lab8.conftest import register as do_register
    headers = do_register(api)
    seen = []
    from app.routers import words
    original = words.owner_filter

    def spy(user):
        seen.append((lab_engine.pool.checkedout(), user.email))
        return original(user)

    monkeypatch.setattr(words, "owner_filter", spy)
    assert api.get("/api/words", headers=headers).status_code == 200
    assert seen == [(0, "student@academy.test")]
