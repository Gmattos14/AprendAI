"""Tests for classes and students endpoints."""

import pytest
import uuid
from httpx import AsyncClient

from app.db.models.user import User
from app.db.models.classe import Classe
from app.db.models.school import School
from tests.conftest import make_auth_header


class TestClassesEndpoints:
    """Tests for /api/v1/classes."""

    @pytest.mark.asyncio
    async def test_create_class(self, client: AsyncClient, teacher: User):
        headers = make_auth_header(teacher)
        response = await client.post(
            "/api/v1/classes",
            json={"name": "6º Ano B", "subject": "Matematica"},
            headers=headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "6º Ano B"
        assert data["subject"] == "Matematica"
        assert data["teacher_id"] == str(teacher.id)
        assert data["school_id"] == str(teacher.school_id)

    @pytest.mark.asyncio
    async def test_professor_cannot_create_class_outside_designated_subject(
        self, client: AsyncClient, teacher: User
    ):
        headers = make_auth_header(teacher)
        response = await client.post(
            "/api/v1/classes",
            json={"name": "6º Ano C", "subject": "Historia"},
            headers=headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_create_class_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/classes",
            json={"name": "7º Ano C", "subject": "Ciências"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_list_classes_empty(self, client: AsyncClient, teacher: User):
        headers = make_auth_header(teacher)
        response = await client.get("/api/v1/classes", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    @pytest.mark.asyncio
    async def test_list_classes_with_data(
        self, client: AsyncClient, teacher: User, classe: Classe
    ):
        headers = make_auth_header(teacher)
        response = await client.get("/api/v1/classes", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert any(c["name"] == "5º Ano A" for c in data["items"])

    @pytest.mark.asyncio
    async def test_get_class_by_id(
        self, client: AsyncClient, teacher: User, classe: Classe, student
    ):
        headers = make_auth_header(teacher)
        response = await client.get(
            f"/api/v1/classes/{classe.id}", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "5º Ano A"
        assert any(s["full_name"] == student.full_name for s in data["students"])

    @pytest.mark.asyncio
    async def test_get_class_not_found(self, client: AsyncClient, teacher: User):
        headers = make_auth_header(teacher)
        fake_id = uuid.uuid4()
        response = await client.get(
            f"/api/v1/classes/{fake_id}", headers=headers
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_create_class_missing_fields(
        self, client: AsyncClient, teacher: User
    ):
        headers = make_auth_header(teacher)
        response = await client.post(
            "/api/v1/classes",
            json={"name": ""},
            headers=headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_list_mandatory_subjects(self, client: AsyncClient, teacher: User):
        headers = make_auth_header(teacher)
        response = await client.get("/api/v1/classes/subjects/mandatory", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        names = {item["name"] for item in data["items"]}
        assert "Matematica" in names

    @pytest.mark.asyncio
    async def test_coordinator_has_full_subject_catalog(
        self, client: AsyncClient, coordinator: User
    ):
        headers = make_auth_header(coordinator)
        response = await client.get("/api/v1/classes/subjects/mandatory", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 10


class TestStudentsEndpoints:
    """Tests for /api/v1/classes/{class_id}/students."""

    @pytest.mark.asyncio
    async def test_create_students_batch(
        self, client: AsyncClient, teacher: User, classe: Classe
    ):
        headers = make_auth_header(teacher)
        response = await client.post(
            f"/api/v1/classes/{classe.id}/students",
            json={
                "students": [
                    {"full_name": "Maria Silva", "enrollment_code": "2026010"},
                    {"full_name": "Pedro Santos"},
                ]
            },
            headers=headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["created"] == 2
        assert len(data["students"]) == 2
        names = [s["full_name"] for s in data["students"]]
        assert "Maria Silva" in names
        assert "Pedro Santos" in names

    @pytest.mark.asyncio
    async def test_create_students_invalid_class(
        self, client: AsyncClient, teacher: User
    ):
        headers = make_auth_header(teacher)
        fake_id = uuid.uuid4()
        response = await client.post(
            f"/api/v1/classes/{fake_id}/students",
            json={"students": [{"full_name": "Test"}]},
            headers=headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_create_students_empty_list(
        self, client: AsyncClient, teacher: User, classe: Classe
    ):
        headers = make_auth_header(teacher)
        response = await client.post(
            f"/api/v1/classes/{classe.id}/students",
            json={"students": []},
            headers=headers,
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_students_unauthenticated(self, client: AsyncClient, classe: Classe):
        response = await client.post(
            f"/api/v1/classes/{classe.id}/students",
            json={"students": [{"full_name": "Test"}]},
        )
        assert response.status_code == 401
