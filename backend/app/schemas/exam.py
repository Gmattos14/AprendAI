"""Exam schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ExamUploadResponse(BaseModel):
    id: uuid.UUID
    title: str
    status: str
    class_id: uuid.UUID
    file_type: str
    uploaded_at: datetime
    task_id: str | None = None

    model_config = {"from_attributes": True}


class ExamListItem(BaseModel):
    id: uuid.UUID
    title: str
    class_name: str
    subject: str
    status: str
    uploaded_at: datetime
    processed_at: datetime | None = None

    model_config = {"from_attributes": True}


class ExamListResponse(BaseModel):
    items: list[ExamListItem]
    total: int
    page: int
    per_page: int


class ExamStatusResponse(BaseModel):
    exam_id: uuid.UUID
    status: str
    progress: int = 0
    message: str = ""
