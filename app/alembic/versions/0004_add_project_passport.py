"""add project passport

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-14 00:00:00

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

from core.config import SETTINGS


revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    schema = SETTINGS.database_schema

    op.add_column("projects", sa.Column("domain_brief", sa.Text(), nullable=True), schema=schema)
    op.add_column("projects", sa.Column("repo_url", sa.Text(), nullable=True), schema=schema)


def downgrade() -> None:
    schema = SETTINGS.database_schema

    op.drop_column("projects", "repo_url", schema=schema)
    op.drop_column("projects", "domain_brief", schema=schema)
