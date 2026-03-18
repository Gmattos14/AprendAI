"""Tests for report endpoints."""

import uuid

import pytest
from httpx import AsyncClient

from app.db.models.classe import Classe
from app.db.models.error_classification import ErrorClassification
from app.db.models.exam import Exam
from app.db.models.exam_result import ExamResult
from app.db.models.reinforcement_task import ReinforcementTask
from app.db.models.student import Student
from app.db.models.user import User
from tests.conftest import make_auth_header


class TestExamReport:
    """Tests for GET /api/v1/reports/exam/{exam_id}."""

    @pytest.mark.asyncio
    async def test_exam_report_with_data(
        self,
        client: AsyncClient,
        teacher: User,
        exam: Exam,
        exam_result: ExamResult,
        error_classification: ErrorClassification,
    ):
        headers = make_auth_header(teacher)
        response = await client.get(
            f"/api/v1/reports/exam/{exam.id}", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["exam"]["title"] == "Prova Bimestral"
        assert data["exam"]["total_students"] >= 1
        assert "error_distribution" in data
        assert "students_summary" in data

    @pytest.mark.asyncio
    async def test_exam_report_not_found(
        self, client: AsyncClient, teacher: User
    ):
        headers = make_auth_header(teacher)
        fake_id = uuid.uuid4()
        response = await client.get(
            f"/api/v1/reports/exam/{fake_id}", headers=headers
        )
        assert response.status_code == 404


class TestStudentReport:
    """Tests for GET /api/v1/reports/student/{student_id}."""

    @pytest.mark.asyncio
    async def test_student_report_with_data(
        self,
        client: AsyncClient,
        teacher: User,
        student: Student,
        exam_result: ExamResult,
        error_classification: ErrorClassification,
        reinforcement_task: ReinforcementTask,
    ):
        headers = make_auth_header(teacher)
        response = await client.get(
            f"/api/v1/reports/student/{student.id}", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["student"]["full_name"] == "João Pedro"
        assert "cognitive_map" in data
        assert "reinforcement_tasks" in data

    @pytest.mark.asyncio
    async def test_student_report_not_found(
        self, client: AsyncClient, teacher: User
    ):
        headers = make_auth_header(teacher)
        fake_id = uuid.uuid4()
        response = await client.get(
            f"/api/v1/reports/student/{fake_id}", headers=headers
        )
        assert response.status_code == 404


class TestClassReport:
    """Tests for GET /api/v1/reports/class/{class_id}."""

    @pytest.mark.asyncio
    async def test_class_report(
        self,
        client: AsyncClient,
        teacher: User,
        classe: Classe,
        exam: Exam,
        exam_result: ExamResult,
        error_classification: ErrorClassification,
    ):
        headers = make_auth_header(teacher)
        response = await client.get(
            f"/api/v1/reports/class/{classe.id}", headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["class_info"]["name"] == "5º Ano A"
        assert "error_distribution" in data
        assert "aggregated_report" in data

    @pytest.mark.asyncio
    async def test_class_report_not_found(
        self, client: AsyncClient, teacher: User
    ):
        headers = make_auth_header(teacher)
        fake_id = uuid.uuid4()
        response = await client.get(
            f"/api/v1/reports/class/{fake_id}", headers=headers
        )
        assert response.status_code == 404


class TestHealthCheck:
    """Tests for GET /api/v1/health."""

    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient, db_session):
        """Health check returns a response (services may show error in test env)."""
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "db" in data
        assert "redis" in data
        assert "ollama" in data
        assert "version" in data
