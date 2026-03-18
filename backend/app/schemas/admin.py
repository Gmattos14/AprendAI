"""Schemas for admin-only management and audit views."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

ALLOWED_SUBJECTS = {
    "portugues",
    "matematica",
    "ingles",
    "ciencias",
    "educacao_fisica",
    "historia",
    "geografia",
    "filosofia",
    "sociologia",
    "artes",
}


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=255)
    role: str = Field(..., pattern=r"^(professor|coordenador)$")
    designated_subject: str | None = Field(default=None, max_length=100)

    @field_validator("password")
    @classmethod
    def password_must_contain_number(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("Senha deve conter pelo menos 1 número")
        return v

    @field_validator("designated_subject")
    @classmethod
    def validate_designated_subject(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if v not in ALLOWED_SUBJECTS:
            raise ValueError("Matéria designada inválida")
        return v


class AdminUserItem(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    designated_subject: str | None
    role: str
    is_active: bool
    created_at: datetime


class AdminUserListResponse(BaseModel):
    items: list[AdminUserItem]
    total: int


class AdminUserStatusUpdateRequest(BaseModel):
    is_active: bool


class AdminUserUpdateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    role: str = Field(..., pattern=r"^(professor|coordenador)$")
    designated_subject: str | None = Field(default=None, max_length=100)
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("designated_subject")
    @classmethod
    def validate_designated_subject(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if v not in ALLOWED_SUBJECTS:
            raise ValueError("Matéria designada inválida")
        return v

    @field_validator("password")
    @classmethod
    def password_must_contain_number(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if not any(c.isdigit() for c in v):
            raise ValueError("Senha deve conter pelo menos 1 número")
        return v


class AdminActivityItem(BaseModel):
    id: uuid.UUID
    action: str
    entity_type: str
    entity_id: str | None
    actor_user_id: uuid.UUID | None
    actor_name: str
    actor_email: str | None
    actor_subject: str | None
    details: dict
    created_at: datetime


class AdminActivityListResponse(BaseModel):
    items: list[AdminActivityItem]
    total: int


class AdminCalendarItem(BaseModel):
    exam_id: uuid.UUID
    title: str
    subject: str
    class_name: str
    teacher_name: str
    teacher_subject: str | None
    scheduled_at: datetime
    status: str


class AdminCalendarResponse(BaseModel):
    items: list[AdminCalendarItem]
    total: int
