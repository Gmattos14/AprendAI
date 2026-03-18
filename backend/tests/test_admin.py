"""Tests for admin-only endpoints."""

import pytest
from httpx import AsyncClient
from app.db.models.user import User
from tests.conftest import make_auth_header


@pytest.mark.asyncio
async def test_admin_list_users_for_school(
    client: AsyncClient,
    coordinator: User,
    teacher: User,
):
    response = await client.get(
        "/api/v1/admin/users",
        headers=make_auth_header(coordinator),
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 2
    emails = {item["email"] for item in data["items"]}
    assert coordinator.email in emails
    assert teacher.email in emails


@pytest.mark.asyncio
async def test_professor_cannot_access_admin_endpoints(
    client: AsyncClient,
    teacher: User,
):
    response = await client.get(
        "/api/v1/admin/users",
        headers=make_auth_header(teacher),
    )

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_admin_create_and_deactivate_user(
    client: AsyncClient,
    coordinator: User,
):
    create_response = await client.post(
        "/api/v1/admin/users",
        headers=make_auth_header(coordinator),
        json={
            "email": "novo.professor@escola.com",
            "password": "senha123",
            "full_name": "Novo Professor",
            "role": "professor",
        },
    )
    assert create_response.status_code == 201
    created = create_response.json()
    assert created["is_active"] is True

    update_response = await client.patch(
        f"/api/v1/admin/users/{created['id']}/status",
        headers=make_auth_header(coordinator),
        json={"is_active": False},
    )
    assert update_response.status_code == 200
    updated = update_response.json()
    assert updated["is_active"] is False


@pytest.mark.asyncio
async def test_admin_update_user_profile(
    client: AsyncClient,
    coordinator: User,
):
    create_response = await client.post(
        "/api/v1/admin/users",
        headers=make_auth_header(coordinator),
        json={
            "email": "professor.editar@escola.com",
            "password": "senha123",
            "full_name": "Professor Editar",
            "role": "professor",
            "designated_subject": "matematica",
        },
    )
    assert create_response.status_code == 201
    created = create_response.json()

    edit_response = await client.patch(
        f"/api/v1/admin/users/{created['id']}",
        headers=make_auth_header(coordinator),
        json={
            "email": "professor.editar2@escola.com",
            "full_name": "Professor Atualizado",
            "role": "professor",
            "designated_subject": "historia",
            "password": "novaSenha123",
        },
    )

    assert edit_response.status_code == 200
    edited = edit_response.json()
    assert edited["email"] == "professor.editar2@escola.com"
    assert edited["full_name"] == "Professor Atualizado"
    assert edited["designated_subject"] == "historia"

    login_old = await client.post(
        "/api/v1/auth/login",
        json={"email": "professor.editar2@escola.com", "password": "senha123"},
    )
    assert login_old.status_code == 401

    login_new = await client.post(
        "/api/v1/auth/login",
        json={"email": "professor.editar2@escola.com", "password": "novaSenha123"},
    )
    assert login_new.status_code == 200


@pytest.mark.asyncio
async def test_admin_activity_includes_teacher_changes(
    client: AsyncClient,
    coordinator: User,
    teacher: User,
):
    class_response = await client.post(
        "/api/v1/classes",
        headers=make_auth_header(teacher),
        json={"name": "6o Ano B", "subject": "Portugues"},
    )
    assert class_response.status_code == 201

    activity_response = await client.get(
        "/api/v1/admin/activity",
        headers=make_auth_header(coordinator),
    )
    assert activity_response.status_code == 200
    items = activity_response.json()["items"]
    actions = {item["action"] for item in items}
    assert "CLASS_CREATED" in actions


@pytest.mark.asyncio
async def test_admin_calendar_lists_school_exams(
    client: AsyncClient,
    coordinator: User,
    exam,
):
    response = await client.get(
        "/api/v1/admin/calendar",
        headers=make_auth_header(coordinator),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] >= 1
    exam_ids = {item["exam_id"] for item in payload["items"]}
    assert str(exam.id) in exam_ids
