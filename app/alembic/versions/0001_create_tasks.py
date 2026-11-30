"""create tasks table

Revision ID: 0001
Revises:
Create Date: 2026-11-29 23:30:00

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

from core.config import SETTINGS


revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema=SETTINGS.database_schema,
    )


def downgrade() -> None:
    op.drop_table("tasks", schema=SETTINGS.database_schema)
