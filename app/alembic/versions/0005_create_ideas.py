"""create ideas

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-15 00:00:00

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

from core.config import SETTINGS


revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    schema = SETTINGS.database_schema

    op.create_table(
        "ideas",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("voice_transcript", sa.Text(), nullable=True),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="new"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema=schema,
    )
    op.create_foreign_key(
        "fk_ideas_user_id_users",
        "ideas",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
        source_schema=schema,
        referent_schema=schema,
    )
    op.create_foreign_key(
        "fk_ideas_project_id_projects",
        "ideas",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="SET NULL",
        source_schema=schema,
        referent_schema=schema,
    )


def downgrade() -> None:
    schema = SETTINGS.database_schema

    op.drop_constraint("fk_ideas_project_id_projects", "ideas", schema=schema, type_="foreignkey")
    op.drop_constraint("fk_ideas_user_id_users", "ideas", schema=schema, type_="foreignkey")
    op.drop_table("ideas", schema=schema)
