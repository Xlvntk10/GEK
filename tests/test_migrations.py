"""Миграции Alembic и начальные данные: схема миграции совпадает с моделями, seed идемпотентен."""
from sqlalchemy import inspect
from sqlmodel import Session, SQLModel, select

from app.database.db import make_engine
from app.database.models import CommissionMember, Defense, Score, StudyGroup
from scripts.prepare_db import migrate
from seed import STUDENTS, seed


def schema(engine):
    inspector = inspect(engine)
    tables = {}
    for table in inspector.get_table_names():
        if table == "alembic_version":
            continue
        tables[table] = {
            "columns": {(c["name"], c["nullable"]) for c in inspector.get_columns(table)},
            "foreign_keys": {(tuple(fk["constrained_columns"]), fk["referred_table"],
                              (fk.get("options") or {}).get("ondelete")) for fk in inspector.get_foreign_keys(table)},
            "indexes": {(i["name"], bool(i["unique"])) for i in inspector.get_indexes(table)},
        }
    return tables


def test_alembic_migration_matches_models(tmp_path):
    migrated = make_engine("sqlite:///" + migrate(tmp_path / "migrated.db").as_posix())
    created = make_engine("sqlite:///" + (tmp_path / "created.db").as_posix())
    SQLModel.metadata.create_all(created)
    try:
        assert schema(migrated) == schema(created)
    finally:
        migrated.dispose()
        created.dispose()


def test_migration_on_existing_database_makes_backup_and_keeps_data(tmp_path):
    path = migrate(tmp_path / "gek.db", tmp_path / "backups")
    engine = make_engine("sqlite:///" + path.as_posix())
    seed(engine)
    engine.dispose()
    migrate(path, tmp_path / "backups")  # повторный запуск: копия в backups/, данные на месте
    assert len(list((tmp_path / "backups").glob("gek-*.db"))) == 1
    engine = make_engine("sqlite:///" + path.as_posix())
    with Session(engine) as session:
        assert len(session.exec(select(Defense)).all()) == len(STUDENTS)
    engine.dispose()


def test_seed_creates_commission_and_group_once(tmp_path):
    engine = make_engine("sqlite:///" + (tmp_path / "seed.db").as_posix())
    first = seed(engine)
    second = seed(engine)
    assert first == {"members": 5, "groups": 1, "defenses": 20, "scores": 0}
    assert second == {"members": 0, "groups": 0, "defenses": 0, "scores": 0}
    with Session(engine) as session:
        members = session.exec(select(CommissionMember).order_by(CommissionMember.position)).all()
        assert [m.title for m in members] == ["Председатель ГЭК"] + ["Член комиссии"] * 4
        group = session.exec(select(StudyGroup)).one()
        assert group.name == "ИС-24 А4"
        queue = session.exec(select(Defense).order_by(Defense.order_no)).all()
        assert [d.status for d in queue[:2]] == ["current", "waiting"]
        assert "Кусымбаев Алан Талгатулы" in {d.student_name for d in queue}
    engine.dispose()


def test_seed_demo_results_fill_statistics_once(tmp_path):
    engine = make_engine("sqlite:///" + (tmp_path / "demo.db").as_posix())
    assert seed(engine, demo_results=True)["scores"] == 45
    assert seed(engine, demo_results=True)["scores"] == 0
    with Session(engine) as session:
        done = session.exec(select(Defense).where(Defense.status == "done")).all()
        assert len(done) == 8 and all(d.final_grade for d in done)
        assert len(session.exec(select(Score)).all()) == 45
        assert len(session.exec(select(Defense).where(Defense.status == "current")).all()) == 1
    engine.dispose()
