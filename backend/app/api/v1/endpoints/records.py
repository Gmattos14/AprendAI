"""Records endpoints for classes and exams (assignments, announcements, notes, grades)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select

from app.api.deps import CurrentUser, DB
from app.core.exceptions import ClassNotFoundError, ExamNotFoundError, ForbiddenError, StudentNotFoundError
from app.db.models.activity_log import ActivityLog
from app.db.models.classe import Classe
from app.db.models.exam import Exam
from app.db.models.exam_result import ExamResult
from app.db.models.student import Student
from app.schemas.records import (
    GradeUpsertRequest,
    GradeUpsertResponse,
    RecordCreateRequest,
    RecordListResponse,
    RecordResponse,
    RecordType,
)
from app.services.access_policy import can_access_class, can_access_exam
from app.services import audit_service

router = APIRouter(tags=["records"])


async def _get_class(db: DB, class_id: uuid.UUID, user: CurrentUser) -> Classe:
    result = await db.execute(
        select(Classe).where(Classe.id == class_id, Classe.school_id == user.school_id)
    )
    classe = result.scalar_one_or_none()
    if not classe:
        raise ClassNotFoundError(str(class_id))
    if not can_access_class(user, classe):
        raise ForbiddenError("Professor sem acesso a esta turma")
    return classe


async def _get_exam(db: DB, exam_id: uuid.UUID, user: CurrentUser) -> Exam:
    result = await db.execute(
        select(Exam).where(Exam.id == exam_id, Exam.school_id == user.school_id)
    )
    exam = result.scalar_one_or_none()
    if not exam:
        raise ExamNotFoundError(str(exam_id))
    if not can_access_exam(user, exam):
        raise ForbiddenError("Professor sem acesso a esta prova")
    return exam


async def _student_name_map(
    db: DB,
    student_ids: list[uuid.UUID],
    school_id: uuid.UUID,
) -> dict[uuid.UUID, str]:
    if not student_ids:
        return {}
    result = await db.execute(
        select(Student).where(
            Student.id.in_(student_ids),
            Student.school_id == school_id,
        )
    )
    return {s.id: s.full_name for s in result.scalars().all()}


def _record_from_log(log: ActivityLog, names: dict[uuid.UUID, str]) -> RecordResponse:
    details: dict[str, Any] = log.details if isinstance(log.details, dict) else {}
    student_id_raw = details.get("student_id")
    student_id = None
    if isinstance(student_id_raw, str):
        try:
            student_id = uuid.UUID(student_id_raw)
        except ValueError:
            student_id = None

    due_date = None
    due_date_raw = details.get("due_date")
    if isinstance(due_date_raw, str):
        try:
            due_date = datetime.fromisoformat(due_date_raw)
        except ValueError:
            due_date = None

    score = None
    score_raw = details.get("score")
    if score_raw is not None:
        try:
            score = Decimal(str(score_raw))
        except Exception:
            score = None

    return RecordResponse(
        id=log.id,
        type=details.get("type", "announcement"),
        title=details.get("title", "Registro"),
        content=details.get("content"),
        student_id=student_id,
        student_name=names.get(student_id) if student_id else None,
        score=score,
        due_date=due_date,
        created_at=log.created_at,
    )


@router.get("/classes/{class_id}/records", response_model=RecordListResponse)
async def list_class_records(
    class_id: uuid.UUID,
    db: DB,
    user: CurrentUser,
    record_type: RecordType | None = Query(default=None, alias="type"),
    student_id: uuid.UUID | None = Query(default=None),
    created_from: datetime | None = Query(default=None),
    created_to: datetime | None = Query(default=None),
    q: str | None = Query(default=None, min_length=1, max_length=120),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
) -> RecordListResponse:
    await _get_class(db, class_id, user)

    filters = [
        ActivityLog.school_id == user.school_id,
        ActivityLog.entity_type == "class_record",
        ActivityLog.entity_id == str(class_id),
    ]
    if record_type:
        filters.append(ActivityLog.details["type"].astext == record_type)
    if student_id:
        filters.append(ActivityLog.details["student_id"].astext == str(student_id))
    if created_from:
        filters.append(ActivityLog.created_at >= created_from)
    if created_to:
        filters.append(ActivityLog.created_at <= created_to)
    if q:
        search = f"%{q.strip()}%"
        filters.append(
            or_(
                ActivityLog.details["title"].astext.ilike(search),
                ActivityLog.details["content"].astext.ilike(search),
            )
        )

    total_result = await db.execute(
        select(func.count()).select_from(ActivityLog).where(*filters)
    )
    total = total_result.scalar() or 0

    result = await db.execute(
        select(ActivityLog)
        .where(*filters)
        .order_by(ActivityLog.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    logs = result.scalars().all()

    student_ids: set[uuid.UUID] = set()
    for log in logs:
        sid = log.details.get("student_id") if isinstance(log.details, dict) else None
        if isinstance(sid, str):
            try:
                student_ids.add(uuid.UUID(sid))
            except ValueError:
                pass
    name_map = await _student_name_map(db, list(student_ids), user.school_id)

    items = [_record_from_log(log, name_map) for log in logs]
    return RecordListResponse(items=items, total=total, page=page, per_page=per_page)


@router.post("/classes/{class_id}/records", response_model=RecordResponse, status_code=201)
async def create_class_record(
    class_id: uuid.UUID,
    data: RecordCreateRequest,
    db: DB,
    user: CurrentUser,
) -> RecordResponse:
    await _get_class(db, class_id, user)

    student_name = None
    if data.student_id:
        student_result = await db.execute(
            select(Student).where(
                Student.id == data.student_id,
                Student.class_id == class_id,
                Student.school_id == user.school_id,
            )
        )
        student = student_result.scalar_one_or_none()
        if not student:
            raise StudentNotFoundError(str(data.student_id))
        student_name = student.full_name

    details = {
        "type": data.type,
        "title": data.title,
        "content": data.content,
        "student_id": str(data.student_id) if data.student_id else None,
        "score": float(data.score) if data.score is not None else None,
        "due_date": data.due_date.isoformat() if data.due_date else None,
    }

    log = await audit_service.log_event(
        db,
        school_id=user.school_id,
        actor_user_id=user.id,
        action="CLASS_RECORD_CREATED",
        entity_type="class_record",
        entity_id=str(class_id),
        details=details,
    )

    return RecordResponse(
        id=log.id,
        type=data.type,
        title=data.title,
        content=data.content,
        student_id=data.student_id,
        student_name=student_name,
        score=data.score,
        due_date=data.due_date,
        created_at=log.created_at,
    )


@router.get("/exams/{exam_id}/records", response_model=RecordListResponse)
async def list_exam_records(
    exam_id: uuid.UUID,
    db: DB,
    user: CurrentUser,
    record_type: RecordType | None = Query(default=None, alias="type"),
    student_id: uuid.UUID | None = Query(default=None),
    created_from: datetime | None = Query(default=None),
    created_to: datetime | None = Query(default=None),
    q: str | None = Query(default=None, min_length=1, max_length=120),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
) -> RecordListResponse:
    await _get_exam(db, exam_id, user)

    filters = [
        ActivityLog.school_id == user.school_id,
        ActivityLog.entity_type == "exam_record",
        ActivityLog.entity_id == str(exam_id),
    ]
    if record_type:
        filters.append(ActivityLog.details["type"].astext == record_type)
    if student_id:
        filters.append(ActivityLog.details["student_id"].astext == str(student_id))
    if created_from:
        filters.append(ActivityLog.created_at >= created_from)
    if created_to:
        filters.append(ActivityLog.created_at <= created_to)
    if q:
        search = f"%{q.strip()}%"
        filters.append(
            or_(
                ActivityLog.details["title"].astext.ilike(search),
                ActivityLog.details["content"].astext.ilike(search),
            )
        )

    total_result = await db.execute(
        select(func.count()).select_from(ActivityLog).where(*filters)
    )
    total = total_result.scalar() or 0

    result = await db.execute(
        select(ActivityLog)
        .where(*filters)
        .order_by(ActivityLog.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    logs = result.scalars().all()

    student_ids: set[uuid.UUID] = set()
    for log in logs:
        sid = log.details.get("student_id") if isinstance(log.details, dict) else None
        if isinstance(sid, str):
            try:
                student_ids.add(uuid.UUID(sid))
            except ValueError:
                pass
    name_map = await _student_name_map(db, list(student_ids), user.school_id)

    items = [_record_from_log(log, name_map) for log in logs]
    return RecordListResponse(items=items, total=total, page=page, per_page=per_page)


@router.post("/exams/{exam_id}/records", response_model=RecordResponse, status_code=201)
async def create_exam_record(
    exam_id: uuid.UUID,
    data: RecordCreateRequest,
    db: DB,
    user: CurrentUser,
) -> RecordResponse:
    exam = await _get_exam(db, exam_id, user)

    student_name = None
    if data.student_id:
        student_result = await db.execute(
            select(Student).where(
                Student.id == data.student_id,
                Student.class_id == exam.class_id,
                Student.school_id == user.school_id,
            )
        )
        student = student_result.scalar_one_or_none()
        if not student:
            raise StudentNotFoundError(str(data.student_id))
        student_name = student.full_name

    details = {
        "type": data.type,
        "title": data.title,
        "content": data.content,
        "student_id": str(data.student_id) if data.student_id else None,
        "score": float(data.score) if data.score is not None else None,
        "due_date": data.due_date.isoformat() if data.due_date else None,
    }

    log = await audit_service.log_event(
        db,
        school_id=user.school_id,
        actor_user_id=user.id,
        action="EXAM_RECORD_CREATED",
        entity_type="exam_record",
        entity_id=str(exam_id),
        details=details,
    )

    return RecordResponse(
        id=log.id,
        type=data.type,
        title=data.title,
        content=data.content,
        student_id=data.student_id,
        student_name=student_name,
        score=data.score,
        due_date=data.due_date,
        created_at=log.created_at,
    )


@router.post("/exams/{exam_id}/grades", response_model=GradeUpsertResponse)
async def upsert_exam_grade(
    exam_id: uuid.UUID,
    data: GradeUpsertRequest,
    db: DB,
    user: CurrentUser,
) -> GradeUpsertResponse:
    exam = await _get_exam(db, exam_id, user)

    student_result = await db.execute(
        select(Student).where(
            Student.id == data.student_id,
            Student.class_id == exam.class_id,
            Student.school_id == user.school_id,
        )
    )
    student = student_result.scalar_one_or_none()
    if not student:
        raise StudentNotFoundError(str(data.student_id))

    result = await db.execute(
        select(ExamResult)
        .where(ExamResult.exam_id == exam_id, ExamResult.student_id == data.student_id)
        .order_by(ExamResult.created_at.desc())
        .limit(1)
    )
    exam_result = result.scalar_one_or_none()

    if exam_result:
        exam_result.score = data.score
    else:
        exam_result = ExamResult(
            exam_id=exam_id,
            student_id=data.student_id,
            school_id=user.school_id,
            raw_answer=None,
            score=data.score,
        )
        db.add(exam_result)

    await db.flush()

    await audit_service.log_event(
        db,
        school_id=user.school_id,
        actor_user_id=user.id,
        action="EXAM_GRADE_UPDATED",
        entity_type="exam",
        entity_id=str(exam_id),
        details={
            "student_id": str(data.student_id),
            "score": float(data.score),
        },
    )

    return GradeUpsertResponse(
        exam_id=exam_id,
        student_id=data.student_id,
        score=data.score,
    )
