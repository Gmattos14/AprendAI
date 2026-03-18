"""Students endpoints — batch create students in a class."""

import uuid

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.core.exceptions import ClassNotFoundError, ForbiddenError
from app.db.models.classe import Classe
from app.db.models.student import Student
from app.schemas.student import (
    StudentBatchCreateRequest,
    StudentBatchCreateResponse,
    StudentResponse,
)
from app.services import audit_service
from app.services.access_policy import can_access_class

router = APIRouter(prefix="/classes", tags=["students"])


@router.post(
    "/{class_id}/students",
    response_model=StudentBatchCreateResponse,
    status_code=201,
)
async def create_students(
    class_id: uuid.UUID,
    data: StudentBatchCreateRequest,
    db: DB,
    user: CurrentUser,
) -> StudentBatchCreateResponse:
    """Batch-create students in a class."""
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

    created_students: list[StudentResponse] = []
    for s in data.students:
        student = Student(
            school_id=user.school_id,
            class_id=class_id,
            full_name=s.full_name,
            enrollment_code=s.enrollment_code,
        )
        db.add(student)
        await db.flush()
        created_students.append(
            StudentResponse(id=student.id, full_name=student.full_name)
        )

    await audit_service.log_event(
        db,
        school_id=user.school_id,
        actor_user_id=user.id,
        action="STUDENTS_BATCH_CREATED",
        entity_type="class",
        entity_id=str(class_id),
        details={"created": len(created_students)},
    )

    return StudentBatchCreateResponse(
        created=len(created_students),
        students=created_students,
    )
