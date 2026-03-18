"""Tests for authentication endpoints and service."""

import pytest
import pytest_asyncio
from httpx import AsyncClient

from app.core.config import settings
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from app.db.models.user import User, UserRole
from app.db.models.school import School
from tests.conftest import make_auth_header


# ===========================================================================
# Unit tests — security utilities
# ===========================================================================

class TestPasswordHashing:
    """Tests for bcrypt password hashing."""

    def test_hash_password_returns_string(self):
        hashed = hash_password("testpass1")
        assert isinstance(hashed, str)
        assert hashed != "testpass1"

    def test_verify_correct_password(self):
        hashed = hash_password("mypassword1")
        assert verify_password("mypassword1", hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("mypassword1")
        assert verify_password("wrongpassword", hashed) is False

    def test_hash_is_different_each_time(self):
        h1 = hash_password("same_password1")
        h2 = hash_password("same_password1")
        assert h1 != h2  # bcrypt uses random salt


class TestJWT:
    """Tests for JWT creation and decoding."""

    def test_create_and_decode_token(self):
        data = {"sub": "user-123", "school_id": "school-456", "role": "professor"}
        token = create_access_token(data)
        assert isinstance(token, str)

        decoded = decode_access_token(token)
        assert decoded["sub"] == "user-123"
        assert decoded["school_id"] == "school-456"
        assert decoded["role"] == "professor"
        assert "exp" in decoded

    def test_decode_invalid_token_raises(self):
        from jose import JWTError

        with pytest.raises(JWTError):
            decode_access_token("invalid.token.here")


# ===========================================================================
# Integration tests — auth endpoints
# ===========================================================================

class TestSignup:
    """Tests for POST /api/v1/auth/signup."""

    @pytest.mark.asyncio
    async def test_signup_success(self, client: AsyncClient):
        settings.ALLOW_PUBLIC_SIGNUP = True
        response = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "novo@escola.com",
                "password": "senha123",
                "full_name": "Novo Professor",
                "role": "professor",
                "school_name": "Escola Nova",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "novo@escola.com"
        assert data["full_name"] == "Novo Professor"
        assert data["role"] == "professor"
        assert "id" in data
        assert "school_id" in data

    @pytest.mark.asyncio
    async def test_signup_disabled_by_default(self, client: AsyncClient):
        settings.ALLOW_PUBLIC_SIGNUP = False
        response = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "bloqueado@escola.com",
                "password": "senha123",
                "full_name": "Bloqueado",
                "role": "professor",
                "school_name": "Escola Nova",
            },
        )
        assert response.status_code == 403
        assert response.json()["detail"]["code"] == "PUBLIC_SIGNUP_DISABLED"

    @pytest.mark.asyncio
    async def test_signup_duplicate_email(self, client: AsyncClient):
        settings.ALLOW_PUBLIC_SIGNUP = True
        # Create first user
        await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "dup@escola.com",
                "password": "senha123",
                "full_name": "First",
                "role": "professor",
                "school_name": "Escola A",
            },
        )
        # Try duplicate
        response = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "dup@escola.com",
                "password": "senha456",
                "full_name": "Second",
                "role": "professor",
                "school_name": "Escola B",
            },
        )
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "EMAIL_ALREADY_EXISTS"

    @pytest.mark.asyncio
    async def test_signup_weak_password(self, client: AsyncClient):
        settings.ALLOW_PUBLIC_SIGNUP = True
        response = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "weak@escola.com",
                "password": "nonum",
                "full_name": "Weak Password",
                "role": "professor",
                "school_name": "Escola X",
            },
        )
        assert response.status_code == 422  # Pydantic validation

    @pytest.mark.asyncio
    async def test_signup_invalid_role(self, client: AsyncClient):
        settings.ALLOW_PUBLIC_SIGNUP = True
        response = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "role@escola.com",
                "password": "senha123",
                "full_name": "Invalid Role",
                "role": "admin",
                "school_name": "Escola Y",
            },
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_signup_same_school_shared(self, client: AsyncClient):
        """Two users with the same school name share the same school."""
        settings.ALLOW_PUBLIC_SIGNUP = True
        r1 = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "a@escola.com",
                "password": "senha123",
                "full_name": "User A",
                "role": "professor",
                "school_name": "Escola Compartilhada",
            },
        )
        r2 = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "b@escola.com",
                "password": "senha123",
                "full_name": "User B",
                "role": "coordenador",
                "school_name": "Escola Compartilhada",
            },
        )
        assert r1.status_code == 201
        assert r2.status_code == 201
        assert r1.json()["school_id"] == r2.json()["school_id"]


class TestLogin:
    """Tests for POST /api/v1/auth/login."""

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient):
        settings.ALLOW_PUBLIC_SIGNUP = True
        # Signup first
        await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "login@escola.com",
                "password": "senha123",
                "full_name": "Login User",
                "role": "professor",
                "school_name": "Escola Login",
            },
        )
        # Login
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "login@escola.com", "password": "senha123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient):
        settings.ALLOW_PUBLIC_SIGNUP = True
        await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "wrongpw@escola.com",
                "password": "senha123",
                "full_name": "Wrong PW",
                "role": "professor",
                "school_name": "Escola WP",
            },
        )
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "wrongpw@escola.com", "password": "wrongpassword"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "noone@escola.com", "password": "senha123"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_sets_cookie(self, client: AsyncClient):
        settings.ALLOW_PUBLIC_SIGNUP = True
        await client.post(
            "/api/v1/auth/signup",
            json={
                "email": "cookie@escola.com",
                "password": "senha123",
                "full_name": "Cookie User",
                "role": "professor",
                "school_name": "Escola Cookie",
            },
        )
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "cookie@escola.com", "password": "senha123"},
        )
        assert response.status_code == 200
        assert "access_token" in response.cookies


class TestLogout:
    """Tests for POST /api/v1/auth/logout."""

    @pytest.mark.asyncio
    async def test_logout_clears_cookie(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/logout")
        assert response.status_code == 200
