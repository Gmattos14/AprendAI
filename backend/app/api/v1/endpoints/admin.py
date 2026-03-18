"""Admin endpoints for account management, activity history and exam calendar."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select

from app.api.deps import DB, require_role
from app.core.exceptions import EmailAlreadyExistsError, ForbiddenError, UserNotFoundError
from app.core.security import hash_password
from app.db.models.activity_log import ActivityLog
from app.db.models.classe import Classe
from app.db.models.exam import Exam
from app.db.models.user import User, UserRole
from app.schemas.admin import (
    AdminActivityItem,
    AdminActivityListResponse,
    AdminCalendarItem,
    AdminCalendarResponse,
    AdminUserCreateRequest,
    AdminUserItem,
    AdminUserListResponse,
    AdminUserStatusUpdateRequest,
    AdminUserUpdateRequest,
)
from app.services import audit_service, auth_service

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=AdminUserListResponse)
async def list_users(
    db: DB,
    admin: User = Depends(require_role("coordenador")),
) -> AdminUserListResponse:
    result = await db.execute(
        select(User)
        .where(User.school_id == admin.school_id)
        .order_by(User.created_at.desc())
    )
    users = result.scalars().all()

    return AdminUserListResponse(
        items=[
            AdminUserItem(
                id=u.id,
                email=u.email,
                full_name=u.full_name,
                designated_subject=u.designated_subject,
                role=u.role.value,
                is_active=u.is_active,
                created_at=u.created_at,
            )
            for u in users
        ],
        total=len(users),
    )


@router.post("/users", response_model=AdminUserItem, status_code=201)
async def create_user(
    data: AdminUserCreateRequest,
    db: DB,
    admin: User = Depends(require_role("coordenador")),
) -> AdminUserItem:
    designated_subject = data.designated_subject if data.role == "professor" else None

    user = await auth_service.create_user_for_school(
        db=db,
        school_id=admin.school_id,
        email=data.email,
        password=data.password,
        full_name=data.full_name,
        role=data.role,
        designated_subject=designated_subject,
    )

    await audit_service.log_event(
        db,
        school_id=admin.school_id,
        actor_user_id=admin.id,
        action="ACCOUNT_CREATED",
        entity_type="user",
        entity_id=str(user.id),
        details={
            "email": user.email,
            "role": user.role.value,
            "designated_subject": user.designated_subject,
        },
    )

    return AdminUserItem(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        designated_subject=user.designated_subject,
        role=user.role.value,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.patch("/users/{user_id}/status", response_model=AdminUserItem)
async def update_user_status(
    user_id: uuid.UUID,
    data: AdminUserStatusUpdateRequest,
    db: DB,
    admin: User = Depends(require_role("coordenador")),
) -> AdminUserItem:
    result = await db.execute(
        select(User).where(User.id == user_id, User.school_id == admin.school_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise UserNotFoundError(str(user_id))

    if user.id == admin.id and not data.is_active:
        raise ForbiddenError("Você não pode desativar sua própria conta")

    user.is_active = data.is_active
    await db.flush()

    await audit_service.log_event(
        db,
        school_id=admin.school_id,
        actor_user_id=admin.id,
        action="ACCOUNT_STATUS_UPDATED",
        entity_type="user",
        entity_id=str(user.id),
        details={"is_active": user.is_active, "email": user.email},
    )

    return AdminUserItem(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        designated_subject=user.designated_subject,
        role=user.role.value,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.patch("/users/{user_id}", response_model=AdminUserItem)
async def update_user(
    user_id: uuid.UUID,
    data: AdminUserUpdateRequest,
    db: DB,
    admin: User = Depends(require_role("coordenador")),
) -> AdminUserItem:
    result = await db.execute(
        select(User).where(User.id == user_id, User.school_id == admin.school_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise UserNotFoundError(str(user_id))

    duplicated = await db.execute(select(User).where(User.email == data.email, User.id != user.id))
    if duplicated.scalar_one_or_none():
        raise EmailAlreadyExistsError()

    previous = {
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "designated_subject": user.designated_subject,
    }

    user.email = data.email
    user.full_name = data.full_name
    user.role = UserRole(data.role)
    user.designated_subject = data.designated_subject if data.role == "professor" else None
    if data.password:
        user.hashed_password = hash_password(data.password)
    await db.flush()

    changed_fields = [
        field
        for field in previous
        if previous[field]
        != {
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
            "designated_subject": user.designated_subject,
        }[field]
    ]
    if data.password:
        changed_fields.append("password")

    await audit_service.log_event(
        db,
        school_id=admin.school_id,
        actor_user_id=admin.id,
        action="ACCOUNT_UPDATED",
        entity_type="user",
        entity_id=str(user.id),
        details={
            "email": user.email,
            "role": user.role.value,
            "designated_subject": user.designated_subject,
            "updated_fields": changed_fields,
        },
    )

    return AdminUserItem(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        designated_subject=user.designated_subject,
        role=user.role.value,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.get("/activity", response_model=AdminActivityListResponse)
async def get_activity(
    db: DB,
    admin: User = Depends(require_role("coordenador")),
    limit: int = 100,
) -> AdminActivityListResponse:
    result = await db.execute(
        select(ActivityLog, User)
        .outerjoin(User, User.id == ActivityLog.actor_user_id)
        .where(ActivityLog.school_id == admin.school_id)
        .order_by(desc(ActivityLog.created_at))
        .limit(min(max(limit, 1), 200))
    )

    rows = result.all()
    items = [
        AdminActivityItem(
            id=log.id,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            actor_user_id=log.actor_user_id,
            actor_name=actor.full_name if actor else "Sistema",
            actor_email=actor.email if actor else None,
            actor_subject=actor.designated_subject if actor else None,
            details=log.details,
            created_at=log.created_at,
        )
        for log, actor in rows
    ]

    return AdminActivityListResponse(items=items, total=len(items))


@router.get("/calendar", response_model=AdminCalendarResponse)
async def get_exam_calendar(
    db: DB,
    admin: User = Depends(require_role("coordenador")),
    limit: int = 100,
) -> AdminCalendarResponse:
    result = await db.execute(
        select(Exam, Classe, User)
        .join(Classe, Classe.id == Exam.class_id)
        .join(User, User.id == Exam.teacher_id)
        .where(Exam.school_id == admin.school_id)
        .order_by(desc(Exam.uploaded_at))
        .limit(min(max(limit, 1), 300))
    )

    rows = result.all()
    items = [
        AdminCalendarItem(
            exam_id=exam.id,
            title=exam.title,
            subject=exam.subject,
            class_name=classe.name,
            teacher_name=teacher.full_name,
            teacher_subject=teacher.designated_subject,
            scheduled_at=exam.uploaded_at,
            status=exam.status.value,
        )
        for exam, classe, teacher in rows
    ]

    return AdminCalendarResponse(items=items, total=len(items))
