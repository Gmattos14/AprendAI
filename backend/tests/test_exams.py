"""Tests for exam endpoints."""

import io
import uuid
from unittest.mock import patch, MagicMock

import pytest
from httpx import AsyncClient

from app.db.models.classe import Classe
from app.db.models.exam import Exam, ExamStatus
from app.db.models.school import School
from app.db.models.user import User
from tests.conftest import make_auth_header


class TestExamUpload:
    """Tests for POST /api/v1/exams/upload."""

    @pytest.mark.asyncio
    async def test_upload_csv_success(
        self, client: AsyncClient, teacher: User, classe: Classe, tmp_path
    ):
        headers = make_auth_header(teacher)

        csv_content = b"aluno,resposta,nota\nJoao,2+2=5,6.5\n"

        # Mock Celery task dispatch
        with patch("app.services.exam_service.file_service.save_file") as mock_save:
            mock_save.return_value = "/tmp/test.csv"

            response = await client.post(
                "/api/v1/exams/upload",
                data={
                    "title": "Prova Teste",
                    "class_id": str(classe.id),
                    "subject": "Matemática",
                },
                files={"file": ("prova.csv", csv_content, "text/csv")},
                headers=headers,
            )

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Prova Teste"
        assert data["status"] == "pending"
        assert data["file_type"] == "csv"

    @pytest.mark.asyncio
    async def test_upload_invalid_file_type(
        self, client: AsyncClient, teacher: User, classe: Classe
    ):
        headers = make_auth_header(teacher)

        response = await client.post(
            "/api/v1/exams/upload",
            data={
                "title": "Prova Bad",
                "class_id": str(classe.id),
                "subject": "Matemática",
            },
            files={"file": ("virus.exe", b"MZ...", "application/octet-stream")},
            headers=headers,
        )
        assert response.status_code == 400
        assert response.json()["detail"]["code"] == "INVALID_FILE_TYPE"

    @pytest.mark.asyncio
    async def test_upload_invalid_class_id(
        self, client: AsyncClient, teacher: User
    ):
        headers = make_auth_header(teacher)
        fake_id = uuid.uuid4()

        response = await client.post(
            "/api/v1/exams/upload",
            data={
                "title": "Prova Ghost",
                "class_id": str(fake_id),
                "subject": "Matemática",
            },
            files={"file": ("prova.csv", b"data", "text/csv")},
            headers=headers,
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_upload_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/exams/upload",
            data={"title": "No Auth", "class_id": str(uuid.uuid4()), "subject": "X"},
            files={"file": ("prova.csv", b"data", "text/csv")},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_professor_cannot_upload_exam_outside_designated_subject(
        self,
        client: AsyncClient,
        db_session,
        teacher: User,
        school: School,
    ):
        other_class = Classe(
            school_id=school.id,
            name="8o Ano A",
            subject="Historia",
            teacher_id=teacher.id,
        )
        db_session.add(other_class)
        await db_session.flush()

        headers = make_auth_header(teacher)
        response = await client.post(
            "/api/v1/exams/upload",
            data={
                "title": "Prova Historia",
                "class_id": str(other_class.id),
                "subject": "Historia",
            },
            files={"file": ("prova.csv", b"aluno,resposta\n", "text/csv")},
            headers=headers,
        )
        assert response.status_code == 403


class TestExamList:
    """Tests for GET /api/v1/exams."""

    @pytest.mark.asyncio
    async def test_list_exams_empty(self, client: AsyncClient, teacher: User):
        headers = make_auth_header(teacher)
        response = await client.get("/api/v1/exams", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_list_exams_with_data(
        self, client: AsyncClient, teacher: User, exam: Exam
    ):
        headers = make_auth_header(teacher)
        response = await client.get("/api/v1/exams", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    @pytest.mark.asyncio
    async def test_list_exams_filter_by_status(
        self, client: AsyncClient, teacher: User, exam: Exam
    ):
        headers = make_auth_header(teacher)
        response = await client.get(
            "/api/v1/exams?status=completed", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert all(item["status"] == "completed" for item in data["items"])


class TestExamStatus:
    """Tests for GET /api/v1/exams/{exam_id}/status."""

    @pytest.mark.asyncio
    async def test_get_exam_status(
        self, client: AsyncClient, teacher: User, exam: Exam
    ):
        headers = make_auth_header(teacher)
        response = await client.get(
            f"/api/v1/exams/{exam.id}/status", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["progress"] == 100

    @pytest.mark.asyncio
    async def test_get_exam_status_not_found(
        self, client: AsyncClient, teacher: User
    ):
        headers = make_auth_header(teacher)
        fake_id = uuid.uuid4()
        response = await client.get(
            f"/api/v1/exams/{fake_id}/status", headers=headers
        )
        assert response.status_code == 404
