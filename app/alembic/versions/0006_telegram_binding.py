"""telegram binding

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-16 00:00:00

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

from core.config import SETTINGS


revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    schema = SETTINGS.database_schema

    op.add_column("users", sa.Column("telegram_user_id", sa.BigInteger(), nullable=True), schema=schema)
    op.create_unique_constraint("uq_users_telegram_user_id", "users", ["telegram_user_id"], schema=schema)
    op.add_column(
        "users",
        sa.Column("telegram_active_project_id", sa.Integer(), nullable=True),
        schema=schema,
    )
    op.create_foreign_key(
        "fk_users_telegram_active_project_id_projects",
        "users",
        "projects",
        ["telegram_active_project_id"],
        ["id"],
        ondelete="SET NULL",
        source_schema=schema,
        referent_schema=schema,
    )

    op.create_table(
        "telegram_bind_codes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("code_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema=schema,
    )
    op.create_foreign_key(
        "fk_telegram_bind_codes_user_id_users",
        "telegram_bind_codes",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
        source_schema=schema,
        referent_schema=schema,
    )


def downgrade() -> None:
    schema = SETTINGS.database_schema

    op.drop_constraint("fk_telegram_bind_codes_user_id_users", "telegram_bind_codes", schema=schema, type_="foreignkey")
    op.drop_table("telegram_bind_codes", schema=schema)
    op.drop_constraint(
        "fk_users_telegram_active_project_id_projects",
        "users",
        schema=schema,
        type_="foreignkey",
    )
    op.drop_column("users", "telegram_active_project_id", schema=schema)
    op.drop_constraint("uq_users_telegram_user_id", "users", schema=schema, type_="unique")
    op.drop_column("users", "telegram_user_id", schema=schema)
