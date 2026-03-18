"""Schemas for class/exam records and manual grading."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

RecordType = Literal["assignment", "announcement", "warning", "complaint", "grade"]


class RecordCreateRequest(BaseModel):
    type: RecordType
    title: str = Field(..., min_length=1, max_length=160)
    content: str | None = Field(default=None, max_length=2000)
    student_id: uuid.UUID | None = None
    score: Decimal | None = Field(default=None, ge=0, le=10)
    due_date: datetime | None = None


class RecordResponse(BaseModel):
    id: uuid.UUID
    type: RecordType
    title: str
    content: str | None = None
    student_id: uuid.UUID | None = None
    student_name: str | None = None
    score: Decimal | None = None
    due_date: datetime | None = None
    created_at: datetime


class RecordListResponse(BaseModel):
    items: list[RecordResponse]
    total: int
    page: int
    per_page: int


class GradeUpsertRequest(BaseModel):
    student_id: uuid.UUID
    score: Decimal = Field(..., ge=0, le=10)


class GradeUpsertResponse(BaseModel):
    exam_id: uuid.UUID
    student_id: uuid.UUID
    score: Decimal
