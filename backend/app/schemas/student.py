"""Student schemas."""

import uuid

from pydantic import BaseModel, Field


class StudentCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255)
    enrollment_code: str | None = Field(default=None, max_length=50)


class StudentBatchCreateRequest(BaseModel):
    students: list[StudentCreate] = Field(..., min_length=1, max_length=200)


class StudentResponse(BaseModel):
    id: uuid.UUID
    full_name: str

    model_config = {"from_attributes": True}


class StudentBatchCreateResponse(BaseModel):
    created: int
    students: list[StudentResponse]
