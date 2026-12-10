"""Схема АРМ секретаря ГЭК: комиссия, аккаунты, группы, аттестации, оценки.

Revision ID: 0001_gek
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_gek"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "commissionmember",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(100), nullable=False),
        sa.Column("title", sa.String(60), nullable=False),
        sa.CheckConstraint("position >= 0", name="ck_member_position"),
    )
    op.create_index("ix_commissionmember_position", "commissionmember", ["position"], unique=True)

    op.create_table(
        "geksettings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("secretary_name", sa.String(100), nullable=False),
        sa.Column("commission_title", sa.String(150), nullable=False),
    )

    op.create_table(
        "studygroup",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("specialty", sa.String(150), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_studygroup_name", "studygroup", ["name"], unique=True)

    op.create_table(
        "appuser",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(32), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("commissionmember.id", ondelete="SET NULL"), unique=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("last_login_at", sa.DateTime()),
        sa.CheckConstraint("role IN ('admin', 'chair', 'secretary', 'member')", name="ck_user_role"),
    )
    op.create_index("ix_appuser_username", "appuser", ["username"], unique=True)
    op.create_index("ix_appuser_email", "appuser", ["email"], unique=True)

    op.create_table(
        "authtoken",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("appuser.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_authtoken_user_id", "authtoken", ["user_id"])

    op.create_table(
        "defense",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("studygroup.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_no", sa.Integer(), nullable=False),
        sa.Column("student_name", sa.String(120), nullable=False),
        sa.Column("assessment_type", sa.String(10), nullable=False),
        sa.Column("topic", sa.String(250), nullable=False),
        sa.Column("supervisor", sa.String(120), nullable=False),
        sa.Column("reviewer", sa.String(120), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("final_grade", sa.Integer()),
        sa.Column("confirmed_at", sa.DateTime()),
        sa.Column("confirmed_by_id", sa.Integer(), sa.ForeignKey("appuser.id", ondelete="SET NULL")),
        sa.Column("protocol_number", sa.Integer(), unique=True),
        sa.Column("protocol_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("group_id", "student_name", "assessment_type", name="uq_group_student_type"),
        sa.CheckConstraint("assessment_type IN ('project', 'exam')", name="ck_defense_type"),
        sa.CheckConstraint("status IN ('waiting', 'current', 'skipped', 'done')", name="ck_defense_status"),
        sa.CheckConstraint("final_grade IS NULL OR final_grade BETWEEN 2 AND 5", name="ck_defense_grade"),
    )
    for column in ("group_id", "order_no", "student_name", "assessment_type", "status"):
        op.create_index(f"ix_defense_{column}", "defense", [column])

    op.create_table(
        "score",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("defense_id", sa.Integer(), sa.ForeignKey("defense.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("commissionmember.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("appuser.id", ondelete="SET NULL")),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("defense_id", "member_id", name="uq_defense_member"),
        sa.CheckConstraint("value BETWEEN 2 AND 5", name="ck_score_value"),
    )
    op.create_index("ix_score_defense_id", "score", ["defense_id"])
    op.create_index("ix_score_member_id", "score", ["member_id"])


def downgrade():
    for table in ("score", "defense", "authtoken", "appuser", "studygroup", "geksettings", "commissionmember"):
        op.drop_table(table)
