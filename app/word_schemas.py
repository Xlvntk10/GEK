"""Pydantic-схемы модуля «Личный словарь IELTS» (ЛР 3–4).

Раздельные схемы защищают систему: клиент не может прислать id, owner_id
или системные даты, а при PATCH все поля необязательны.
"""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Skill = Literal["listening", "reading", "writing", "speaking"]
Level = Literal["A1", "A2", "B1", "B2", "C1", "C2"]


def _clean(value, field, required=True):
    if value is None:
        return value
    value = " ".join(str(value).split())
    if required and not value:
        raise ValueError(f"Поле «{field}» не может быть пустым")
    return value


class WordCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    term: str = Field(min_length=1, max_length=80, examples=["resilient"])
    translation: str = Field(min_length=1, max_length=120, examples=["устойчивый"])
    example: str = Field(default="", max_length=300, examples=["Children are remarkably resilient."])
    skill: Skill = "reading"
    level: Level = "B1"
    difficulty: int = Field(default=3, ge=1, le=5)
    is_learned: bool = False

    @field_validator("term", "translation", mode="before")
    @classmethod
    def not_blank(cls, value, info):
        return _clean(value, info.field_name)

    @field_validator("example", mode="before")
    @classmethod
    def tidy_example(cls, value):
        return _clean(value, "example", required=False) or ""


class WordUpdate(BaseModel):
    """PATCH: все поля Optional со значением None — меняются только присланные."""
    model_config = ConfigDict(extra="forbid")
    term: Optional[str] = Field(default=None, min_length=1, max_length=80)
    translation: Optional[str] = Field(default=None, min_length=1, max_length=120)
    example: Optional[str] = Field(default=None, max_length=300)
    skill: Optional[Skill] = None
    level: Optional[Level] = None
    difficulty: Optional[int] = Field(default=None, ge=1, le=5)
    is_learned: Optional[bool] = None

    @field_validator("term", "translation", mode="before")
    @classmethod
    def not_blank(cls, value, info):
        return _clean(value, info.field_name)

    @field_validator("example", mode="before")
    @classmethod
    def tidy_example(cls, value):
        return _clean(value, "example", required=False)

    @model_validator(mode="after")
    def no_null_for_required(self):
        # Явный null для обязательной колонки запрещён: иначе в БД попал бы NULL.
        for name in ("term", "translation", "skill", "level", "difficulty", "is_learned"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"Поле «{name}» нельзя очистить значением null")
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы одно поле для изменения")
        return self


class WordRead(BaseModel):
    id: int
    owner_id: Optional[int]
    term: str
    translation: str
    example: str
    skill: str
    level: str
    difficulty: int
    is_learned: bool
    created_at: datetime
    updated_at: datetime


class DeleteResult(BaseModel):
    id: int
    deleted: bool = True
    message: str
