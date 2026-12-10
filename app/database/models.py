"""Модели базы данных АРМ секретаря ГЭК (ЛР 1–2).

Сущности и связи:

* StudyGroup 1 — N Defense      — учебная группа и её аттестации (очередь защит);
* Defense    1 — N Score        — оценки членов комиссии за одну аттестацию;
* CommissionMember 1 — N Score  — кто выставил оценку (место в составе ГЭК);
* CommissionMember 1 — 0..1 AppUser — аккаунт председателя или члена комиссии;
* AppUser    1 — N AuthToken    — активные сессии (в базе хранится только хеш токена);
* GekSettings — одна строка: дата заседания и ФИО секретаря для протокола.
"""
from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel

# Роли: администратор, председатель ГЭК, секретарь, член комиссии.
ROLES = ("admin", "chair", "secretary", "member")
ASSESSMENT_TYPES = ("project", "exam")  # дипломный проект / государственный экзамен
STATUSES = ("waiting", "current", "skipped", "done")  # в очереди / защищается / пропущен / завершён
GRADES = (2, 3, 4, 5)


def utc_now():
    return datetime.now(timezone.utc)


class CommissionMember(SQLModel, table=True):
    """Место в составе ГЭК. position 0 — председатель, 1–4 — члены комиссии."""
    __table_args__ = (CheckConstraint("position >= 0", name="ck_member_position"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    position: int = Field(index=True, unique=True)
    full_name: str = Field(max_length=100)
    title: str = Field(default="Член комиссии", max_length=60)
    scores: list["Score"] = Relationship(back_populates="member")
    account: Optional["AppUser"] = Relationship(back_populates="member")


class AppUser(SQLModel, table=True):
    """Пользователь сайта и мобильного приложения. Пароль хранится только как хеш scrypt.

    member_id связывает аккаунт председателя или члена комиссии с его строкой оценок.
    Один член комиссии — не больше одного аккаунта (UNIQUE).
    """
    __table_args__ = (CheckConstraint("role IN ('admin', 'chair', 'secretary', 'member')", name="ck_user_role"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True, max_length=32)
    email: str = Field(index=True, unique=True, max_length=254)
    name: str = Field(max_length=80)
    password_hash: str
    role: str = Field(default="member", max_length=16)
    member_id: Optional[int] = Field(default=None, foreign_key="commissionmember.id", unique=True,
                                     ondelete="SET NULL")
    is_active: bool = True
    created_at: datetime = Field(default_factory=utc_now)
    last_login_at: Optional[datetime] = None
    tokens: list["AuthToken"] = Relationship(back_populates="user", cascade_delete=True)
    member: Optional[CommissionMember] = Relationship(back_populates="account")


class AuthToken(SQLModel, table=True):
    """Bearer-токен. В базе хранится только SHA-256 хеш, сам токен знает лишь клиент."""
    token_hash: str = Field(primary_key=True, max_length=64)
    user_id: int = Field(foreign_key="appuser.id", index=True, ondelete="CASCADE")
    created_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime
    user: Optional[AppUser] = Relationship(back_populates="tokens")


class GekSettings(SQLModel, table=True):
    """Реквизиты заседания для протокола (единственная строка id = 1)."""
    id: Optional[int] = Field(default=1, primary_key=True)
    session_date: date = Field(default_factory=date.today)
    secretary_name: str = Field(default="Фамилия И. О.", max_length=100)
    commission_title: str = Field(default="Государственная экзаменационная комиссия", max_length=150)


class StudyGroup(SQLModel, table=True):
    """Учебная группа. Удаление группы удаляет её аттестации и оценки (каскад)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True, max_length=60)
    specialty: str = Field(default="", max_length=150)
    created_at: datetime = Field(default_factory=utc_now)
    defenses: list["Defense"] = Relationship(back_populates="group", cascade_delete=True)


class Defense(SQLModel, table=True):
    """Аттестация студента: защита дипломного проекта или государственный экзамен.

    topic — тема проекта, а для госэкзамена — дисциплина. Руководитель и рецензент
    обязательны только для дипломного проекта. final_grade — решение комиссии (2–5),
    которое председатель фиксирует отдельно от среднего балла.
    """
    __table_args__ = (
        UniqueConstraint("group_id", "student_name", "assessment_type", name="uq_group_student_type"),
        CheckConstraint("assessment_type IN ('project', 'exam')", name="ck_defense_type"),
        CheckConstraint("status IN ('waiting', 'current', 'skipped', 'done')", name="ck_defense_status"),
        CheckConstraint("final_grade IS NULL OR final_grade BETWEEN 2 AND 5", name="ck_defense_grade"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="studygroup.id", index=True, ondelete="CASCADE")
    order_no: int = Field(default=1, index=True)
    student_name: str = Field(index=True, max_length=120)
    assessment_type: str = Field(default="project", index=True, max_length=10)
    topic: str = Field(max_length=250)
    supervisor: str = Field(default="", max_length=120)
    reviewer: str = Field(default="", max_length=120)
    status: str = Field(default="waiting", index=True, max_length=10)
    final_grade: Optional[int] = None
    confirmed_at: Optional[datetime] = None
    confirmed_by_id: Optional[int] = Field(default=None, foreign_key="appuser.id", ondelete="SET NULL")
    protocol_number: Optional[int] = Field(default=None, unique=True)
    protocol_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    group: Optional[StudyGroup] = Relationship(back_populates="defenses")
    scores: list["Score"] = Relationship(back_populates="defense", cascade_delete=True)


class Score(SQLModel, table=True):
    """Оценка одного члена комиссии за одну аттестацию: от 2 до 5, одна на пару (аттестация, член)."""
    __table_args__ = (
        UniqueConstraint("defense_id", "member_id", name="uq_defense_member"),
        CheckConstraint("value BETWEEN 2 AND 5", name="ck_score_value"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    defense_id: int = Field(foreign_key="defense.id", index=True, ondelete="CASCADE")
    member_id: int = Field(foreign_key="commissionmember.id", index=True, ondelete="CASCADE")
    value: int
    updated_by_id: Optional[int] = Field(default=None, foreign_key="appuser.id", ondelete="SET NULL")
    updated_at: datetime = Field(default_factory=utc_now)
    defense: Optional[Defense] = Relationship(back_populates="scores")
    member: Optional[CommissionMember] = Relationship(back_populates="scores")
