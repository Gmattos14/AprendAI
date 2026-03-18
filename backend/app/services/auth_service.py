"""Authentication service — signup and login logic."""

import re
import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidPasswordError,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models.school import School
from app.db.models.user import User, UserRole
from app.schemas.auth import LoginResponse, SignupRequest, SignupResponse


def _slugify(name: str) -> str:
    """Create a URL-safe slug from a school name."""
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug


def _validate_password(password: str) -> None:
    """Enforce minimum 8 chars with at least 1 digit."""
    if len(password) < 8 or not any(c.isdigit() for c in password):
        raise InvalidPasswordError()


async def signup(db: AsyncSession, data: SignupRequest) -> SignupResponse:
    """Register a new user (and school if needed)."""
    # Find or create school
    slug = _slugify(data.school_name)
    result = await db.execute(select(School).where(School.slug == slug))
    school = result.scalar_one_or_none()

    if not school:
        school = School(name=data.school_name, slug=slug)
        db.add(school)
        await db.flush()

    # Create user
    user = await create_user_for_school(
        db=db,
        school_id=school.id,
        email=data.email,
        password=data.password,
        full_name=data.full_name,
        role=data.role,
        designated_subject=data.designated_subject,
    )

    return SignupResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        designated_subject=user.designated_subject,
        role=user.role.value,
        school_id=school.id,
    )


async def create_user_for_school(
    db: AsyncSession,
    school_id: uuid.UUID,
    email: str,
    password: str,
    full_name: str,
    role: str,
    designated_subject: str | None = None,
) -> User:
    """Create a user in an existing school with duplicate checks and password policy."""
    _validate_password(password)

    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none():
        raise EmailAlreadyExistsError()

    user = User(
        school_id=school_id,
        email=email,
        hashed_password=hash_password(password),
        full_name=full_name,
        designated_subject=designated_subject,
        role=UserRole(role),
    )
    db.add(user)
    await db.flush()
    return user


async def login(db: AsyncSession, email: str, password: str) -> LoginResponse:
    """Authenticate user and return a JWT token."""
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.hashed_password):
        raise InvalidCredentialsError()

    if not user.is_active:
        raise InvalidCredentialsError()

    expires = timedelta(hours=settings.JWT_EXPIRATION_HOURS)
    token = create_access_token(
        data={
            "sub": str(user.id),
            "school_id": str(user.school_id),
            "role": user.role.value,
        },
        expires_delta=expires,
    )

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=int(expires.total_seconds()),
    )
