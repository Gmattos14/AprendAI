"""add designated_subject to users

Revision ID: 0004
Revises: 0003
Create Date: 2026-03-16 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("designated_subject", sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "designated_subject")
