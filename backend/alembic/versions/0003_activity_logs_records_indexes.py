"""add activity logs indexes for records queries

Revision ID: 0003
Revises: 0002
Create Date: 2026-03-10 00:00:00.000000
"""

from alembic import op
from sqlalchemy import inspect as sa_inspect

# revision identifiers, used by Alembic.
revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def _existing_indexes(bind) -> set[str]:
    insp = sa_inspect(bind)
    idxs: set[str] = set()
    for idx in insp.get_indexes("activity_logs"):
        idxs.add(idx["name"])
    return idxs


def upgrade() -> None:
    bind = op.get_bind()
    indexes = _existing_indexes(bind)

    if "ix_activity_logs_entity_type" not in indexes:
        op.create_index("ix_activity_logs_entity_type", "activity_logs", ["entity_type"])

    if "ix_activity_logs_entity_id" not in indexes:
        op.create_index("ix_activity_logs_entity_id", "activity_logs", ["entity_id"])

    if "ix_activity_logs_school_entity_created" not in indexes:
        op.create_index(
            "ix_activity_logs_school_entity_created",
            "activity_logs",
            ["school_id", "entity_type", "entity_id", "created_at"],
        )


def downgrade() -> None:
    op.drop_index("ix_activity_logs_school_entity_created", table_name="activity_logs")
    op.drop_index("ix_activity_logs_entity_id", table_name="activity_logs")
    op.drop_index("ix_activity_logs_entity_type", table_name="activity_logs")
