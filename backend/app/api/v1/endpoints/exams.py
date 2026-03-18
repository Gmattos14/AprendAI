"""Exams endpoints — upload and list exams."""

import uuid

from fastapi import APIRouter, File, Form, UploadFile

from app.api.deps import DB, CurrentUser
from app.schemas.exam import ExamListResponse, ExamStatusResponse, ExamUploadResponse
from app.services import exam_service

router = APIRouter(prefix="/exams", tags=["exams"])


@router.post("/upload", response_model=ExamUploadResponse, status_code=201)
async def upload_exam(
    db: DB,
    user: CurrentUser,
    file: UploadFile = File(...),
    title: str = Form(...),
    class_id: uuid.UUID = Form(...),
    subject: str = Form(...),
) -> ExamUploadResponse:
    """Upload an exam file (PDF, image, or CSV) and trigger async processing."""
    file_content = await file.read()

    return await exam_service.create_exam(
        db=db,
        user=user,
        title=title,
        subject=subject,
        class_id=class_id,
        file_content=file_content,
        filename=file.filename or "upload",
        content_type=file.content_type,
        file_size=len(file_content),
    )


@router.get("", response_model=ExamListResponse)
async def list_exams(
    db: DB,
    user: CurrentUser,
    class_id: uuid.UUID | None = None,
    status: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> ExamListResponse:
    """List exams for the current user's school."""
    return await exam_service.list_exams(
        db=db,
        user=user,
        class_id=class_id,
        status=status,
        page=page,
        per_page=per_page,
    )


@router.get("/{exam_id}/status", response_model=ExamStatusResponse)
async def get_exam_status(
    exam_id: uuid.UUID,
    db: DB,
    user: CurrentUser,
) -> ExamStatusResponse:
    """Get processing status for a specific exam."""
    return await exam_service.get_exam_status(
        db=db,
        exam_id=exam_id,
        user=user,
    )
