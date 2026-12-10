"""ЛР 8, п. 3 — тестирование базы данных (DB01–DB14).

Используется отдельная временная база (tmp_path), а не рабочий gek.db: DB11 это проверяет.
Ограничения проверяются на уровне самой СУБД (UNIQUE, NOT NULL, CHECK, FOREIGN KEY),
а транзакции — через commit/rollback.
"""
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.database.db import ROOT, init_db
from app.database.models import AppUser, CommissionMember, Defense, Score, StudyGroup
from tests.conftest import PASSWORD, add_defense, current_id, score_all


@pytest.fixture
def db(engine):
    with Session(engine) as session:
        yield session


def new_group(session, name="ДБ-01"):
    group = StudyGroup(name=name)
    session.add(group)
    session.commit()
    session.refresh(group)
    return group


def new_defense(session, group_id, name="Студент Базы Данных"):
    defense = Defense(group_id=group_id, student_name=name, topic="Тема для проверки БД",
                      supervisor="А. А. Руководитель", reviewer="Б. Б. Рецензент")
    session.add(defense)
    session.commit()
    session.refresh(defense)
    return defense


def test_db01_connection_and_tables_exist(engine):
    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar() == 1
        tables = {row[0] for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))}
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1
    assert {"appuser", "authtoken", "commissionmember", "geksettings", "studygroup", "defense", "score"} <= tables


def test_db02_create_read_update_delete(db):
    group = new_group(db)
    defense = new_defense(db, group.id)
    loaded = db.exec(select(Defense).where(Defense.student_name == "Студент Базы Данных")).one()
    assert loaded.id == defense.id and loaded.status == "waiting"
    loaded.topic = "Изменённая тема"
    db.add(loaded)
    db.commit()
    db.expire_all()
    assert db.get(Defense, defense.id).topic == "Изменённая тема"
    db.delete(loaded)
    db.commit()
    assert db.get(Defense, defense.id) is None


def test_db03_unique_constraints(db):
    group = new_group(db)
    new_defense(db, group.id)
    with pytest.raises(IntegrityError):
        new_defense(db, group.id)  # тот же студент, та же группа, тот же вид
    db.rollback()
    with pytest.raises(IntegrityError):
        new_group(db, "ДБ-01")
    db.rollback()
    member = db.exec(select(CommissionMember)).first()
    defense = db.exec(select(Defense)).first()
    db.add(Score(defense_id=defense.id, member_id=member.id, value=5))
    db.commit()
    db.add(Score(defense_id=defense.id, member_id=member.id, value=4))  # вторая оценка того же члена
    with pytest.raises(IntegrityError):
        db.commit()


def test_db04_not_null_and_check_constraints(engine):
    with engine.begin() as connection:
        group = connection.execute(text("SELECT id FROM studygroup")).scalar()
        member = connection.execute(text("SELECT id FROM commissionmember")).scalar()
        defense = connection.execute(text("SELECT id FROM defense")).scalar()
    ids = {"group": group, "member": member, "defense": defense}
    checks = [  # параметры передаются через :имя, а не подстановкой в строку SQL
        "INSERT INTO studygroup (specialty, created_at) VALUES ('x', '2026-01-01')",  # name NOT NULL
        "INSERT INTO score (defense_id, member_id, value, updated_at) VALUES (:defense, :member, 6, '2026-01-01')",
        "UPDATE defense SET final_grade = 1 WHERE id = :defense",
        "UPDATE defense SET status = 'lost' WHERE group_id = :group",
        "UPDATE appuser SET role = 'root'",
    ]
    with engine.connect() as connection:
        connection.execute(text("INSERT INTO appuser (username, email, name, password_hash, role, is_active, created_at)"
                                " VALUES ('u', 'u@gek.test', 'U', 'scrypt$0$0', 'member', 1, '2026-01-01')"))
        connection.commit()
        for statement in checks:
            with pytest.raises(IntegrityError):
                connection.execute(text(statement), {k: v for k, v in ids.items() if f":{k}" in statement})
            connection.rollback()


def test_db05_foreign_key_rejects_unknown_group_and_member(db):
    db.add(Defense(group_id=999, student_name="Без группы", topic="Тема"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    defense = db.exec(select(Defense)).first()
    db.add(Score(defense_id=defense.id, member_id=999, value=4))
    with pytest.raises(IntegrityError):
        db.commit()


def test_db06_cascade_delete_keeps_integrity(api, engine, group_id, chair, members, admin):
    defense = current_id(engine, group_id)
    score_all(api, defense, chair, members)
    with Session(engine) as session:
        assert len(session.exec(select(Score).where(Score.defense_id == defense)).all()) == 5
        session.delete(session.get(StudyGroup, group_id))  # группа → аттестации → оценки
        session.commit()
        assert session.exec(select(Defense)).all() == []
        assert session.exec(select(Score)).all() == []
        # Удаление автора оценки не ломает ссылки: ON DELETE SET NULL.
        assert session.exec(text("PRAGMA foreign_key_check")).all() == []


def test_db07_transaction_rollback_on_error_discards_all_changes(db):
    group = new_group(db)
    db.add(Defense(group_id=group.id, student_name="Первый в транзакции", topic="Тема 1"))
    db.add(Defense(group_id=group.id, student_name="Первый в транзакции", topic="Тема 2"))  # нарушает UNIQUE
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    assert db.exec(select(Defense).where(Defense.group_id == group.id)).all() == []


def test_db08_explicit_transaction_commit_and_rollback(engine):
    with Session(engine) as session:
        with session.begin():
            session.add(StudyGroup(name="Сохранена"))
        with pytest.raises(RuntimeError):
            with session.begin():
                session.add(StudyGroup(name="Откатится"))
                session.flush()  # запись уже отправлена в БД внутри транзакции
                raise RuntimeError("сбой посреди транзакции")
    with Session(engine) as check:
        names = {g.name for g in check.exec(select(StudyGroup)).all()}
    assert "Сохранена" in names and "Откатится" not in names


def test_db09_api_rolls_back_failed_write_and_stays_usable(api, secretary, group_id):
    add_defense(api, secretary, group_id)
    duplicate = api.post("/api/defenses", json={"group_id": group_id, "student_name": "ТЕСТОВ ТЕСТ ТЕСТОВИЧ",
                                                "topic": "Тема", "supervisor": "А. Б. В.", "reviewer": "Г. Д. Е."},
                         headers=secretary)
    assert duplicate.status_code == 409
    assert add_defense(api, secretary, group_id, student_name="Следующий Студент")["id"] > 0
    assert api.get("/api/defenses", headers=secretary).headers["x-total-count"] == "22"


def test_db10_api_data_persists_between_app_restarts(engine, secretary, group_id):
    from fastapi.testclient import TestClient
    from app.main import create_app
    with TestClient(create_app(engine)) as first:
        defense_id = add_defense(first, secretary, group_id)["id"]
    with TestClient(create_app(engine)) as restarted:
        assert restarted.get(f"/api/defenses/{defense_id}", headers=secretary).status_code == 200


def test_db11_tests_use_isolated_database_not_real_data(engine, tmp_path):
    tested = Path(engine.url.database).resolve()
    assert tmp_path.resolve() in tested.parents
    assert tested != (ROOT / "gek.db").resolve()


def test_db12_connection_pool_covers_api_threadpool(engine):
    """BUG11 (найден Locust, 100 VU): пул 5 + 10 соединений < 40 потоков FastAPI → TimeoutError/500."""
    pool = engine.pool
    threads = 40  # пул потоков anyio, в котором FastAPI выполняет sync-обработчики
    assert pool.size() + pool._max_overflow >= threads


def test_db13_login_releases_connection_before_password_check(api, engine, monkeypatch):
    """Во время медленной проверки scrypt соединение с БД уже возвращено в пул."""
    from app.services import auth
    api.post("/api/auth/register", json={"email": "pool@gek.test", "password": PASSWORD, "name": "Пул"})
    seen = []
    original = auth.verify_password

    def spy(password, stored):
        seen.append(engine.pool.checkedout())
        return original(password, stored)

    monkeypatch.setattr("app.services.auth.verify_password", spy)
    response = api.post("/api/auth/login", json={"login": "pool@gek.test", "password": PASSWORD})
    assert response.status_code == 200 and seen == [0]


def test_db14_token_check_releases_connection_before_handler(api, engine, secretary, monkeypatch):
    """BUG15 (150 VU): после проверки токена соединение возвращено в пул до запуска обработчика."""
    from app.routers import defenses
    seen = []
    original = defenses.commission

    def spy(session):
        seen.append(engine.pool.checkedout())
        return original(session)

    monkeypatch.setattr(defenses, "commission", spy)
    assert api.get("/api/defenses/1", headers=secretary).status_code == 200
    # Открыто одно соединение — сессия самого обработчика, соединение проверки токена уже вернулось.
    assert seen == [1]


def test_db15_init_db_is_idempotent_and_keeps_data(engine):
    with Session(engine) as session:
        before = len(session.exec(select(Defense)).all())
    engine._gek_ready = False
    init_db(engine)
    with Session(engine) as session:
        assert len(session.exec(select(Defense)).all()) == before == 20
        assert session.exec(select(AppUser)).all() == []
