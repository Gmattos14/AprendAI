"""Audit helper service used by admin and teacher actions."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.activity_log import ActivityLog


async def log_event(
    db: AsyncSession,
    *,
    school_id: uuid.UUID,
    actor_user_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> ActivityLog:
    """Persist an audit event in the current transaction."""
    event = ActivityLog(
        school_id=school_id,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
    )
    db.add(event)
    await db.flush()
    return event
