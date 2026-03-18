"""Auth endpoints — signup and login."""

from fastapi import APIRouter, Response

from app.api.deps import CurrentUser, DB
from app.core.config import settings
from app.core.exceptions import PublicSignupDisabledError
from app.schemas.auth import (
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    SignupRequest,
    SignupResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=SignupResponse, status_code=201)
async def signup(data: SignupRequest, db: DB) -> SignupResponse:
    """Register a new user. Creates a school if the name is new."""
    if not settings.ALLOW_PUBLIC_SIGNUP:
        raise PublicSignupDisabledError()
    return await auth_service.signup(db, data)


@router.post("/login", response_model=LoginResponse)
async def login(data: LoginRequest, response: Response, db: DB) -> LoginResponse:
    """Authenticate and return JWT. Also sets HTTP-only cookie."""
    result = await auth_service.login(db, data.email, data.password)

    # Set JWT in HTTP-only cookie for browser clients
    response.set_cookie(
        key="access_token",
        value=result.access_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=result.expires_in,
    )

    return result


@router.post("/logout")
async def logout(response: Response) -> dict:
    """Clear the auth cookie."""
    response.delete_cookie("access_token")
    return {"message": "Logout realizado com sucesso"}


@router.get("/me", response_model=CurrentUserResponse)
async def me(user: CurrentUser) -> CurrentUserResponse:
    """Return authenticated user profile to drive frontend role-based UX."""
    return CurrentUserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        designated_subject=user.designated_subject,
        role=user.role.value,
        school_id=user.school_id,
        is_active=user.is_active,
    )
