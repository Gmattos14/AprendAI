"""API dependencies: authentication, current user, tenant isolation."""

import uuid
from typing import Annotated

from fastapi import Depends, Request
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ForbiddenError,
    InvalidCredentialsError,
    TokenExpiredError,
)
from app.core.security import decode_access_token
from app.db.models.user import User
from app.db.session import get_async_session


async def get_db(
    session: AsyncSession = Depends(get_async_session),
) -> AsyncSession:
    """Dependency that yields a DB session."""
    return session


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """Extract JWT from cookie or Authorization header and return the active user."""
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]

    if not token:
        raise InvalidCredentialsError()

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise TokenExpiredError()

    user_id = payload.get("sub")
    if not user_id:
        raise InvalidCredentialsError()

    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise InvalidCredentialsError()

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the obtained user is active."""
    if not current_user.is_active:
        raise ForbiddenError("Conta desativada")
    return current_user


def require_role(*roles: str):
    """Factory that returns a dependency checking the user has one of the given roles."""

    async def _check_role(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.role.value not in roles:
            raise ForbiddenError(f"Requer papel: {', '.join(roles)}")
        return current_user

    return _check_role


# Convenience type aliases
DB = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_active_user)]
