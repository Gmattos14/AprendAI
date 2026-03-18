"""Reports endpoints — exam, student, and class reports + health check."""

import uuid
from typing import Annotated

import redis
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.api.deps import DB, CurrentUser
from app.core.config import settings
from app.schemas.report import (
    ClassReportResponse,
    ExamReportResponse,
    HealthResponse,
    StudentReportResponse,
)
from app.services import report_service
from app.services.ollama_client import ollama_client

router = APIRouter(tags=["reports"])


@router.get("/reports/exam/{exam_id}", response_model=ExamReportResponse)
async def get_exam_report(
    exam_id: uuid.UUID,
    db: DB,
    user: CurrentUser,
) -> ExamReportResponse:
    """Get a full report for a specific exam."""
    return await report_service.get_exam_report(db, exam_id, user)


@router.get("/reports/student/{student_id}", response_model=StudentReportResponse)
async def get_student_report(
    student_id: uuid.UUID,
    db: DB,
    user: CurrentUser,
    exam_id: Annotated[uuid.UUID | None, Query()] = None,
) -> StudentReportResponse:
    """Get the cognitive map report for a student."""
    return await report_service.get_student_report(
        db, student_id, user, exam_id
    )


@router.get("/reports/class/{class_id}", response_model=ClassReportResponse)
async def get_class_report(
    class_id: uuid.UUID,
    db: DB,
    user: CurrentUser,
) -> ClassReportResponse:
    """Get an aggregated report for a class."""
    return await report_service.get_class_report(db, class_id, user)


@router.get("/health", response_model=HealthResponse)
async def health_check(db: DB) -> HealthResponse:
    """Check health of all services: DB, Redis, Ollama."""
    # DB check
    db_status = "ok"
    try:
        from sqlalchemy import text
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    # Redis check
    redis_status = "ok"
    try:
        r = redis.from_url(settings.REDIS_URL)
        r.ping()
    except Exception:
        redis_status = "error"

    # Ollama check
    ollama_status = "ok" if ollama_client.is_healthy() else "error"

    overall = "healthy" if all(
        s == "ok" for s in [db_status, redis_status, ollama_status]
    ) else "degraded"

    return HealthResponse(
        status=overall,
        db=db_status,
        redis=redis_status,
        ollama=ollama_status,
        version=settings.APP_VERSION,
    )
