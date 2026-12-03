"""add users and task owner

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-30 20:00:00

"""

from uuid import uuid4
from datetime import datetime
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

from core.config import SETTINGS


revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BOOTSTRAP_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$pbSPAXgB8SH7L+1PH0caqQ$up+OwZRndJx9Si1CLrQvAOG4FXTGrjI3f/nLntbn7ck"
)


def upgrade() -> None:
    schema = SETTINGS.database_schema

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema=schema,
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True, schema=schema)

    op.add_column("tasks", sa.Column("user_id", sa.Integer(), nullable=True), schema=schema)

    users = sa.table(
        "users",
        sa.column("id", sa.Integer()),
        sa.column("email", sa.String()),
        sa.column("password_hash", sa.String()),
        sa.column("created_at", sa.DateTime()),
        schema=schema,
    )
    tasks = sa.table("tasks", sa.column("user_id", sa.Integer()), schema=schema)

    bootstrap_email = f"bootstrap-{uuid4().hex}@invalid.local"
    op.execute(
        users.insert().values(
            email=bootstrap_email,
            password_hash=BOOTSTRAP_PASSWORD_HASH,
            created_at=datetime.now(),
        )
    )

    bootstrap_id = sa.select(users.c.id).where(users.c.email == bootstrap_email).scalar_subquery()
    op.execute(tasks.update().values(user_id=bootstrap_id))

    op.alter_column("tasks", "user_id", existing_type=sa.Integer(), nullable=False, schema=schema)
    op.create_foreign_key(
        "fk_tasks_user_id_users",
        "tasks",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
        source_schema=schema,
        referent_schema=schema,
    )


def downgrade() -> None:
    schema = SETTINGS.database_schema

    op.drop_constraint("fk_tasks_user_id_users", "tasks", schema=schema, type_="foreignkey")
    op.drop_column("tasks", "user_id", schema=schema)
    op.drop_index("ix_users_email", table_name="users", schema=schema)
    op.drop_table("users", schema=schema)
