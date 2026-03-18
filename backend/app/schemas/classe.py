"""Class (Turma) schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.student import StudentResponse


class ClassCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    subject: str = Field(..., min_length=1, max_length=100)


class ClassResponse(BaseModel):
    id: uuid.UUID
    name: str
    subject: str
    school_id: uuid.UUID
    teacher_id: uuid.UUID | None = None
    students: list[StudentResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ClassListItem(BaseModel):
    id: uuid.UUID
    name: str
    subject: str
    student_count: int = 0

    model_config = {"from_attributes": True}


class ClassListResponse(BaseModel):
    items: list[ClassListItem]
    total: int
