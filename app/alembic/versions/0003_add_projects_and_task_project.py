"""add projects and task project

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-05 00:00:00

"""

from datetime import datetime
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from core.config import SETTINGS


revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_BOARD_CONFIG = ["к выполнению", "в работе", "выполнена"]


def upgrade() -> None:
    schema = SETTINGS.database_schema
    now = datetime.now()

    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("board_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "name", name="uq_projects_user_id_name"),
        schema=schema,
    )
    op.create_foreign_key(
        "fk_projects_user_id_users",
        "projects",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
        source_schema=schema,
        referent_schema=schema,
    )

    op.add_column("tasks", sa.Column("project_id", sa.Integer(), nullable=True), schema=schema)

    tasks = sa.table(
        "tasks",
        sa.column("id", sa.Integer()),
        sa.column("user_id", sa.Integer()),
        sa.column("project_id", sa.Integer()),
        schema=schema,
    )
    projects = sa.table(
        "projects",
        sa.column("id", sa.Integer()),
        sa.column("user_id", sa.Integer()),
        sa.column("name", sa.String()),
        sa.column("description", sa.Text()),
        sa.column("board_config", postgresql.JSONB(astext_type=sa.Text())),
        sa.column("created_at", sa.DateTime()),
        sa.column("updated_at", sa.DateTime()),
        schema=schema,
    )

    connection = op.get_bind()
    user_ids = [
        row[0] for row in connection.execute(sa.select(tasks.c.user_id).where(tasks.c.project_id.is_(None)).distinct())
    ]

    for user_id in user_ids:
        result = connection.execute(
            projects.insert()
            .values(
                user_id=user_id,
                name="Входящие",
                description=None,
                board_config=DEFAULT_BOARD_CONFIG,
                created_at=now,
                updated_at=now,
            )
            .returning(projects.c.id)
        )
        project_id = result.scalar_one()
        connection.execute(
            tasks.update().where(tasks.c.user_id == user_id, tasks.c.project_id.is_(None)).values(project_id=project_id)
        )

    op.alter_column("tasks", "project_id", existing_type=sa.Integer(), nullable=False, schema=schema)
    op.create_foreign_key(
        "fk_tasks_project_id_projects",
        "tasks",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE",
        source_schema=schema,
        referent_schema=schema,
    )
    op.create_index("ix_tasks_user_id_project_id", "tasks", ["user_id", "project_id"], schema=schema)


def downgrade() -> None:
    schema = SETTINGS.database_schema

    op.drop_index("ix_tasks_user_id_project_id", table_name="tasks", schema=schema)
    op.drop_constraint("fk_tasks_project_id_projects", "tasks", schema=schema, type_="foreignkey")
    op.drop_column("tasks", "project_id", schema=schema)
    op.drop_constraint("fk_projects_user_id_users", "projects", schema=schema, type_="foreignkey")
    op.drop_table("projects", schema=schema)
