"""Exam service — upload orchestration and queries."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.exceptions import ClassNotFoundError, ExamNotFoundError, ForbiddenError
from app.db.models.classe import Classe
from app.db.models.exam import Exam, ExamStatus, FileType
from app.db.models.user import User
from app.schemas.exam import (
    ExamListItem,
    ExamListResponse,
    ExamStatusResponse,
    ExamUploadResponse,
)
from app.services import audit_service
from app.services.access_policy import can_access_class, can_access_exam, can_create_or_edit_subject, user_is_professor
from app.services import file_service


async def create_exam(
    db: AsyncSession,
    user: User,
    title: str,
    subject: str,
    class_id: uuid.UUID,
    file_content: bytes,
    filename: str,
    content_type: str | None,
    file_size: int,
) -> ExamUploadResponse:
    """Validate file, persist, create DB record, and dispatch Celery task."""
    # Validate class belongs to user's school
    result = await db.execute(
        select(Classe).where(
            Classe.id == class_id,
            Classe.school_id == user.school_id,
        )
    )
    classe = result.scalar_one_or_none()
    if not classe:
        raise ClassNotFoundError(str(class_id))
    if not can_access_class(user, classe):
        raise ForbiddenError("Professor sem acesso a esta turma")
    if not can_create_or_edit_subject(user, subject):
        raise ForbiddenError("Professor so pode enviar provas da materia designada")

    # Validate and save file
    file_type_str = file_service.validate_file(content_type, file_size)

    exam_id = uuid.uuid4()
    file_path = await file_service.save_file(
        file_content, filename, user.school_id, exam_id
    )

    # Create exam record
    exam = Exam(
        id=exam_id,
        school_id=user.school_id,
        class_id=class_id,
        teacher_id=user.id,
        title=title,
        subject=subject,
        file_path=file_path,
        file_type=FileType(file_type_str),
        status=ExamStatus.PENDING,
    )
    db.add(exam)
    await db.flush()

    await audit_service.log_event(
        db,
        school_id=user.school_id,
        actor_user_id=user.id,
        action="EXAM_UPLOADED",
        entity_type="exam",
        entity_id=str(exam.id),
        details={
            "title": exam.title,
            "subject": exam.subject,
            "class_id": str(exam.class_id),
        },
    )

    # Dispatch Celery task (imported lazily to avoid circular imports)
    task_id: str | None = None
    try:
        from app.workers.tasks.process_exam import process_exam_task

        result = process_exam_task.delay(str(exam.id))
        task_id = result.id
    except Exception:
        # If Celery is unavailable, exam stays pending; can be retried later
        pass

    return ExamUploadResponse(
        id=exam.id,
        title=exam.title,
        status=exam.status.value,
        class_id=exam.class_id,
        file_type=exam.file_type.value,
        uploaded_at=exam.uploaded_at,
        task_id=task_id,
    )


async def list_exams(
    db: AsyncSession,
    user: User,
    class_id: uuid.UUID | None = None,
    status: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> ExamListResponse:
    """List exams for a school with optional filters."""
    query = (
        select(Exam)
        .options(joinedload(Exam.classe))
        .where(Exam.school_id == user.school_id)
    )

    if user_is_professor(user):
        query = query.where(Exam.teacher_id == user.id)

    if class_id:
        query = query.where(Exam.class_id == class_id)
    if status:
        query = query.where(Exam.status == ExamStatus(status))

    # Count
    count_query = select(func.count()).select_from(
        query.with_only_columns(Exam.id).subquery()
    )
    total = (await db.execute(count_query)).scalar() or 0

    # Paginate
    query = query.order_by(Exam.uploaded_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    exams = result.unique().scalars().all()

    if user_is_professor(user):
        exams = [exam for exam in exams if can_access_exam(user, exam)]
        total = len(exams)

    items = [
        ExamListItem(
            id=e.id,
            title=e.title,
            class_name=e.classe.name if e.classe else "",
            subject=e.subject,
            status=e.status.value,
            uploaded_at=e.uploaded_at,
            processed_at=e.processed_at,
        )
        for e in exams
    ]

    return ExamListResponse(items=items, total=total, page=page, per_page=per_page)


async def get_exam_status(
    db: AsyncSession,
    exam_id: uuid.UUID,
    user: User,
) -> ExamStatusResponse:
    """Get processing status for a specific exam."""
    result = await db.execute(
        select(Exam).where(Exam.id == exam_id, Exam.school_id == user.school_id)
    )
    exam = result.scalar_one_or_none()
    if not exam:
        raise ExamNotFoundError(str(exam_id))
    if not can_access_exam(user, exam):
        raise ForbiddenError("Professor sem acesso a esta prova")

    progress_map = {
        ExamStatus.PENDING: (0, "Aguardando processamento..."),
        ExamStatus.PROCESSING: (50, "Processando..."),
        ExamStatus.COMPLETED: (100, "Processamento concluído"),
        ExamStatus.ERROR: (0, "Erro no processamento"),
    }
    progress, message = progress_map.get(exam.status, (0, ""))

    return ExamStatusResponse(
        exam_id=exam.id,
        status=exam.status.value,
        progress=progress,
        message=message,
    )
