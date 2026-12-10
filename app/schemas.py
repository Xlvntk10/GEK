"""Pydantic-схемы запросов и ответов API ГЭК.

extra="forbid": лишние и системные поля (id, status, final_grade, protocol_number…)
в теле запроса отклоняются с 422 — клиент не может подменить их напрямую.
"""
from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AssessmentType = Literal["project", "exam"]
Status = Literal["waiting", "current", "skipped", "done"]
Grade = Literal[2, 3, 4, 5]


def clean_text(value):
    """Убирает пробелы по краям и повторные пробелы внутри; None остаётся None."""
    return " ".join(str(value).split()) if value is not None else None


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Группы -----------------------------------------------------------------------

class GroupCreate(Strict):
    name: str = Field(min_length=2, max_length=60, examples=["ИС-24 А4"])
    specialty: str = Field(default="", max_length=150, examples=["Информационные системы"])

    _clean = field_validator("name", "specialty", mode="before")(classmethod(lambda cls, v: clean_text(v)))


class GroupUpdate(Strict):
    name: Optional[str] = Field(default=None, min_length=2, max_length=60)
    specialty: Optional[str] = Field(default=None, max_length=150)

    _clean = field_validator("name", "specialty", mode="before")(classmethod(lambda cls, v: clean_text(v)))

    @model_validator(mode="after")
    def not_empty(self):
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы одно поле для изменения")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Название группы не может быть пустым")
        return self


class GroupRead(BaseModel):
    id: int
    name: str
    specialty: str
    created_at: datetime
    total: int = 0
    completed: int = 0
    current_defense_id: Optional[int] = None


# --- Аттестации -------------------------------------------------------------------

class DefenseFields(Strict):
    _clean = field_validator("student_name", "topic", "supervisor", "reviewer", mode="before", check_fields=False)(
        classmethod(lambda cls, v: clean_text(v)))


class DefenseCreate(DefenseFields):
    group_id: int = Field(gt=0)
    student_name: str = Field(min_length=3, max_length=120, examples=["Кусымбаев Алан Талгатулы"])
    assessment_type: AssessmentType = "project"
    topic: str = Field(min_length=3, max_length=250, examples=["Автоматизация учёта ИТ-оборудования предприятия"],
                       description="Тема дипломного проекта или дисциплина госэкзамена")
    supervisor: str = Field(default="", max_length=120, examples=["М. Б. Ахметов"])
    reviewer: str = Field(default="", max_length=120, examples=["К. С. Ибраева"])

    @model_validator(mode="after")
    def project_needs_supervisor_and_reviewer(self):
        if self.assessment_type == "project" and (len(self.supervisor) < 3 or len(self.reviewer) < 3):
            raise ValueError("Для дипломного проекта укажите руководителя и рецензента (от 3 символов)")
        return self


class DefenseUpdate(DefenseFields):
    """PATCH: меняются только переданные поля. Очередь, оценки и итог меняются отдельными действиями."""
    student_name: Optional[str] = Field(default=None, min_length=3, max_length=120)
    assessment_type: Optional[AssessmentType] = None
    topic: Optional[str] = Field(default=None, min_length=3, max_length=250)
    supervisor: Optional[str] = Field(default=None, max_length=120)
    reviewer: Optional[str] = Field(default=None, max_length=120)
    order_no: Optional[int] = Field(default=None, ge=1, le=10_000)

    @model_validator(mode="after")
    def not_empty(self):
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы одно поле для изменения")
        for name in ("student_name", "assessment_type", "topic", "order_no"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"Поле {name} не может быть пустым")
        return self


class ScoreRead(BaseModel):
    member_id: int
    position: int
    member_name: str
    title: str
    value: Optional[int] = None


class DefenseRead(BaseModel):
    id: int
    group_id: int
    group_name: str
    order_no: int
    student_name: str
    assessment_type: AssessmentType
    assessment_name: str
    topic: str
    supervisor: str
    reviewer: str
    status: Status
    status_name: str
    scores: list[ScoreRead]
    scored: int
    members_total: int
    average: Optional[float] = None
    suggested_grade: Optional[int] = None
    suggested_grade_name: Optional[str] = None
    final_grade: Optional[int] = None
    final_grade_name: Optional[str] = None
    confirmed_at: Optional[datetime] = None
    protocol_number: Optional[int] = None
    protocol_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ScoreInput(Strict):
    value: Grade = Field(description="Оценка от 2 до 5")
    member_id: Optional[int] = Field(default=None, gt=0,
                                     description="Только для администратора: чью строку исправить")


class ConfirmInput(Strict):
    final_grade: Grade = Field(description="Итоговая оценка по решению комиссии")


# --- Комиссия ---------------------------------------------------------------------

class MemberRead(BaseModel):
    id: int
    position: int
    full_name: str
    title: str
    account_id: Optional[int] = None
    account_username: Optional[str] = None


class CommissionRead(BaseModel):
    session_date: date
    secretary_name: str
    commission_title: str
    members: list[MemberRead]


class MemberInput(Strict):
    full_name: str = Field(min_length=3, max_length=100)

    _clean = field_validator("full_name", mode="before")(classmethod(lambda cls, v: clean_text(v)))


class CommissionUpdate(Strict):
    session_date: Optional[date] = None
    secretary_name: Optional[str] = Field(default=None, min_length=3, max_length=100)
    commission_title: Optional[str] = Field(default=None, min_length=3, max_length=150)
    members: Optional[list[MemberInput]] = Field(default=None, min_length=5, max_length=5,
                                                 description="Ровно пять: председатель и четыре члена")

    _clean = field_validator("secretary_name", "commission_title", mode="before")(
        classmethod(lambda cls, v: clean_text(v)))

    @model_validator(mode="after")
    def not_empty(self):
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы одно поле для изменения")
        return self
