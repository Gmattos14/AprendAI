"""Auth schemas for request/response validation."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=255)
    role: str = Field(..., pattern=r"^(professor|coordenador)$")
    designated_subject: str | None = Field(default=None, max_length=100)
    school_name: str = Field(..., min_length=1, max_length=255)

    @field_validator("password")
    @classmethod
    def password_must_contain_number(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("Senha deve conter pelo menos 1 número")
        return v


class SignupResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    designated_subject: str | None
    role: str
    school_id: uuid.UUID

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class CurrentUserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    designated_subject: str | None
    role: str
    school_id: uuid.UUID
    is_active: bool

    model_config = {"from_attributes": True}


class TokenPayload(BaseModel):
    sub: str  # user_id
    school_id: str
    role: str
    exp: int
