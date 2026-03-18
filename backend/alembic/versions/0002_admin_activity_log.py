"""add activity logs for admin area

Revision ID: 0002
Revises: 0001
Create Date: 2026-03-08 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers, used by Alembic.
revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def _existing(bind) -> tuple[set, set]:
    insp = sa_inspect(bind)
    existing_tables = set(insp.get_table_names())
    existing_indexes: set[str] = set()
    for tname in existing_tables:
        for idx in insp.get_indexes(tname):
            existing_indexes.add(idx["name"])
    return existing_tables, existing_indexes


def upgrade() -> None:
    bind = op.get_bind()
    tables, indexes = _existing(bind)

    if "activity_logs" not in tables:
        op.create_table(
            "activity_logs",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("school_id", UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
            sa.Column("actor_user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("action", sa.String(80), nullable=False),
            sa.Column("entity_type", sa.String(80), nullable=False),
            sa.Column("entity_id", sa.String(120), nullable=True),
            sa.Column("details", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )

    if "ix_activity_logs_school_id" not in indexes:
        op.create_index("ix_activity_logs_school_id", "activity_logs", ["school_id"])
    if "ix_activity_logs_actor_user_id" not in indexes:
        op.create_index("ix_activity_logs_actor_user_id", "activity_logs", ["actor_user_id"])
    if "ix_activity_logs_created_at" not in indexes:
        op.create_index("ix_activity_logs_created_at", "activity_logs", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_activity_logs_created_at", table_name="activity_logs")
    op.drop_index("ix_activity_logs_actor_user_id", table_name="activity_logs")
    op.drop_index("ix_activity_logs_school_id", table_name="activity_logs")
    op.drop_table("activity_logs")
