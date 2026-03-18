"""Pytest configuration and shared fixtures."""

import asyncio
import uuid
from collections.abc import AsyncGenerator, Generator
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import StaticPool, event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.models.classe import Classe
from app.db.models.cognitive_report import CognitiveReport, ReportType
from app.db.models.activity_log import ActivityLog
from app.db.models.error_classification import ErrorCategory, ErrorClassification
from app.db.models.exam import Exam, ExamStatus, FileType
from app.db.models.exam_result import ExamResult
from app.db.models.reinforcement_task import ReinforcementTask
from app.db.models.school import School
from app.db.models.student import Student
from app.db.models.user import User, UserRole

# ---------------------------------------------------------------------------
# Async PostgreSQL engine for testing (use same DB as dev with test schema)
# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "postgresql+asyncpg://educai:educai_secret@db:5432/educai_test"

engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
)

TestSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    """Create all tables before each test and drop them after."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield a clean DB session for each test."""
    async with TestSessionLocal() as session:
        yield session


# ---------------------------------------------------------------------------
# FastAPI test app with overridden dependencies
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def app(db_session: AsyncSession) -> FastAPI:
    """Create a test FastAPI app with DB dependency override."""
    from app.api.deps import get_db
    from app.main import create_app

    test_app = create_app()

    async def _override_get_db():
        yield db_session

    test_app.dependency_overrides[get_db] = _override_get_db
    return test_app


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    """HTTPX async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# Seed data fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def school(db_session: AsyncSession) -> School:
    """Create a test school."""
    s = School(name="Escola Teste", slug="escola-teste")
    db_session.add(s)
    await db_session.flush()
    return s


@pytest_asyncio.fixture
async def teacher(db_session: AsyncSession, school: School) -> User:
    """Create a test teacher user."""
    u = User(
        school_id=school.id,
        email="professor@teste.com",
        hashed_password=hash_password("senha123"),
        full_name="Professor Teste",
        designated_subject="matematica",
        role=UserRole.PROFESSOR,
    )
    db_session.add(u)
    await db_session.flush()
    return u


@pytest_asyncio.fixture
async def coordinator(db_session: AsyncSession, school: School) -> User:
    """Create a test coordenador user."""
    u = User(
        school_id=school.id,
        email="coordenador@teste.com",
        hashed_password=hash_password("senha123"),
        full_name="Coordenador Teste",
        role=UserRole.COORDENADOR,
    )
    db_session.add(u)
    await db_session.flush()
    return u


@pytest_asyncio.fixture
async def classe(db_session: AsyncSession, school: School, teacher: User) -> Classe:
    """Create a test class."""
    c = Classe(
        school_id=school.id,
        name="5º Ano A",
        subject="Matemática",
        teacher_id=teacher.id,
    )
    db_session.add(c)
    await db_session.flush()
    return c


@pytest_asyncio.fixture
async def student(db_session: AsyncSession, school: School, classe: Classe) -> Student:
    """Create a test student."""
    s = Student(
        school_id=school.id,
        class_id=classe.id,
        full_name="João Pedro",
        enrollment_code="2026001",
    )
    db_session.add(s)
    await db_session.flush()
    return s


@pytest_asyncio.fixture
async def exam(
    db_session: AsyncSession, school: School, classe: Classe, teacher: User
) -> Exam:
    """Create a test exam in completed state."""
    e = Exam(
        school_id=school.id,
        class_id=classe.id,
        teacher_id=teacher.id,
        title="Prova Bimestral",
        subject="Matemática",
        file_path="/tmp/test.pdf",
        file_type=FileType.PDF,
        status=ExamStatus.COMPLETED,
        processed_at=datetime.now(timezone.utc),
    )
    db_session.add(e)
    await db_session.flush()
    return e


@pytest_asyncio.fixture
async def exam_result(
    db_session: AsyncSession, exam: Exam, student: Student, school: School
) -> ExamResult:
    """Create a test exam result."""
    er = ExamResult(
        exam_id=exam.id,
        student_id=student.id,
        school_id=school.id,
        raw_answer="2 + 2 = 5",
        score=Decimal("6.50"),
    )
    db_session.add(er)
    await db_session.flush()
    return er


@pytest_asyncio.fixture
async def error_classification(
    db_session: AsyncSession, exam_result: ExamResult
) -> ErrorClassification:
    """Create a test error classification."""
    ec = ErrorClassification(
        exam_result_id=exam_result.id,
        category=ErrorCategory.CALCULO_OPERACIONAL,
        explanation="O aluno errou a soma simples",
        confidence=Decimal("0.85"),
        raw_llm_response={"response": "test"},
    )
    db_session.add(ec)
    await db_session.flush()
    return ec


@pytest_asyncio.fixture
async def reinforcement_task(
    db_session: AsyncSession, exam_result: ExamResult, student: Student
) -> ReinforcementTask:
    """Create a test reinforcement task."""
    rt = ReinforcementTask(
        exam_result_id=exam_result.id,
        student_id=student.id,
        error_category="calculo_operacional",
        exercises=[
            {
                "enunciado": "Quanto é 3 + 4?",
                "dica": "Conte nos dedos",
                "tipo": "resposta_aberta",
            }
        ],
    )
    db_session.add(rt)
    await db_session.flush()
    return rt


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

def make_auth_header(user: User) -> dict[str, str]:
    """Create a Bearer token header for authentication."""
    token = create_access_token(
        data={
            "sub": str(user.id),
            "school_id": str(user.school_id),
            "role": user.role.value,
        }
    )
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Mock Ollama fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_ollama():
    """Mock OllamaClient to return fixed responses."""
    classification_response = {
        "response": '{"categoria": "conceitual", "explicacao": "O aluno confundiu o conceito"}'
    }

    with patch("app.services.ollama_client.OllamaClient") as mock_cls, \
         patch("app.workers.tasks.classify_error.OllamaClient") as mock_cls2, \
         patch("app.workers.tasks.generate_reinforcement.OllamaClient") as mock_cls3:
        instance = MagicMock()
        instance.generate.return_value = classification_response
        instance.is_healthy.return_value = True
        mock_cls.return_value = instance
        mock_cls2.return_value = instance
        mock_cls3.return_value = instance
        yield instance
