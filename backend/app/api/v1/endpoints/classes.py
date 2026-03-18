"""Classes endpoints — CRUD for turmas."""

import uuid

from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.api.deps import DB, CurrentUser
from app.core.exceptions import ClassNotFoundError, ForbiddenError
from app.db.models.classe import Classe
from app.db.models.student import Student
from app.schemas.classe import (
    ClassCreateRequest,
    ClassListItem,
    ClassListResponse,
    ClassResponse,
)
from app.schemas.curriculum import SubjectCatalogItem, SubjectCatalogResponse
from app.schemas.student import StudentResponse
from app.services import audit_service
from app.services.access_policy import (
    can_access_class,
    can_create_or_edit_subject,
    subject_matches_user_designation,
    user_is_professor,
)

router = APIRouter(prefix="/classes", tags=["classes"])


MANDATORY_SUBJECTS_BRAZIL: tuple[SubjectCatalogItem, ...] = (
    SubjectCatalogItem(code="portugues", name="Lingua Portuguesa", stage="ensino_basico"),
    SubjectCatalogItem(code="matematica", name="Matematica", stage="ensino_basico"),
    SubjectCatalogItem(code="historia", name="Historia", stage="ensino_fundamental"),
    SubjectCatalogItem(code="geografia", name="Geografia", stage="ensino_fundamental"),
    SubjectCatalogItem(code="ciencias", name="Ciencias", stage="ensino_fundamental"),
    SubjectCatalogItem(code="artes", name="Artes", stage="ensino_basico"),
    SubjectCatalogItem(code="educacao_fisica", name="Educacao Fisica", stage="ensino_basico"),
    SubjectCatalogItem(code="ingles", name="Lingua Inglesa", stage="ensino_basico"),
    SubjectCatalogItem(code="filosofia", name="Filosofia", stage="ensino_medio"),
    SubjectCatalogItem(code="sociologia", name="Sociologia", stage="ensino_medio"),
)


@router.get("/subjects/mandatory", response_model=SubjectCatalogResponse)
async def list_mandatory_subjects(user: CurrentUser) -> SubjectCatalogResponse:
    """Return preset mandatory school subjects for Brazilian basic education."""
    if user_is_professor(user):
        allowed_items = [
            item
            for item in MANDATORY_SUBJECTS_BRAZIL
            if subject_matches_user_designation(user, item.code)
        ]
        return SubjectCatalogResponse(items=allowed_items, total=len(allowed_items))

    return SubjectCatalogResponse(
        items=list(MANDATORY_SUBJECTS_BRAZIL),
        total=len(MANDATORY_SUBJECTS_BRAZIL),
    )


@router.post("", response_model=ClassResponse, status_code=201)
async def create_class(
    data: ClassCreateRequest,
    db: DB,
    user: CurrentUser,
) -> ClassResponse:
    """Create a new class (turma) for the teacher's school."""
    if not can_create_or_edit_subject(user, data.subject):
        raise ForbiddenError("Professor so pode criar turmas da materia designada")

    classe = Classe(
        school_id=user.school_id,
        name=data.name,
        subject=data.subject,
        teacher_id=user.id,
    )
    db.add(classe)
    await db.flush()

    await audit_service.log_event(
        db,
        school_id=user.school_id,
        actor_user_id=user.id,
        action="CLASS_CREATED",
        entity_type="class",
        entity_id=str(classe.id),
        details={"name": classe.name, "subject": classe.subject},
    )

    return ClassResponse(
        id=classe.id,
        name=classe.name,
        subject=classe.subject,
        school_id=classe.school_id,
        teacher_id=classe.teacher_id,
        students=[],
    )


@router.get("", response_model=ClassListResponse)
async def list_classes(db: DB, user: CurrentUser) -> ClassListResponse:
    """List all classes accessible to the current user."""
    # Build base query filtering by school
    query = select(Classe).where(Classe.school_id == user.school_id)

    # Professors see only their own classes
    if user.role.value == "professor":
        query = query.where(Classe.teacher_id == user.id)

    result = await db.execute(query)
    classes = result.scalars().all()

    if user_is_professor(user):
        classes = [c for c in classes if can_access_class(user, c)]

    # Count students per class
    items: list[ClassListItem] = []
    for c in classes:
        count_result = await db.execute(
            select(func.count()).where(Student.class_id == c.id)
        )
        student_count = count_result.scalar() or 0
        items.append(
            ClassListItem(
                id=c.id,
                name=c.name,
                subject=c.subject,
                student_count=student_count,
            )
        )

    return ClassListResponse(items=items, total=len(items))


@router.get("/{class_id}", response_model=ClassResponse)
async def get_class(
    class_id: uuid.UUID,
    db: DB,
    user: CurrentUser,
) -> ClassResponse:
    """Get a single class by ID."""
    result = await db.execute(
        select(Classe)
        .options(joinedload(Classe.students))
        .where(
            Classe.id == class_id,
            Classe.school_id == user.school_id,
        )
    )
    classe = result.unique().scalar_one_or_none()
    if not classe:
        raise ClassNotFoundError(str(class_id))
    if not can_access_class(user, classe):
        raise ForbiddenError("Professor sem acesso a esta turma")

    students = [
        StudentResponse(id=student.id, full_name=student.full_name)
        for student in classe.students
    ]

    return ClassResponse(
        id=classe.id,
        name=classe.name,
        subject=classe.subject,
        school_id=classe.school_id,
        teacher_id=classe.teacher_id,
        students=students,
    )
