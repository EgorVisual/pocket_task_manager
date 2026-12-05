import asyncio
from pathlib import Path
from collections.abc import Iterator

import pytest
from alembic import command
from sqlalchemy import text
from alembic.config import Config
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from testcontainers.community.postgres import PostgresContainer

from core.config import SETTINGS


APP_DIR = Path(__file__).resolve().parents[2] / "app"
SCHEMA = SETTINGS.database_schema


@pytest.fixture(scope="module")
def migration_url() -> Iterator[str]:
    with PostgresContainer("postgres:16-alpine") as postgres:
        yield postgres.get_connection_url()


def _upgrade(async_url: str, revision: str) -> None:
    original_url = SETTINGS.database_url
    SETTINGS.database_url = async_url
    try:
        cfg = Config(str(APP_DIR / "alembic.ini"))
        cfg.set_main_option("script_location", str(APP_DIR / "alembic"))
        command.upgrade(cfg, revision)
    finally:
        SETTINGS.database_url = original_url


async def _insert_user_and_task(async_url: str) -> int:
    engine: AsyncEngine = create_async_engine(async_url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            user_id = (
                await conn.execute(
                    text(
                        f'INSERT INTO "{SCHEMA}".users (email, password_hash, created_at) '  # noqa: S608
                        "VALUES (:email, :password_hash, NOW()) RETURNING id"
                    ),
                    {"email": "migrate@example.com", "password_hash": "hash"},
                )
            ).scalar_one()
            await conn.execute(
                text(
                    f'INSERT INTO "{SCHEMA}".tasks (user_id, title, status, created_at, updated_at) '  # noqa: S608
                    "VALUES (:user_id, :title, :status, NOW(), NOW())"
                ),
                {"user_id": user_id, "title": "Мигрированная задача", "status": "к выполнению"},
            )
        return int(user_id)
    finally:
        await engine.dispose()


async def _verify(async_url: str, user_id: int) -> None:
    engine: AsyncEngine = create_async_engine(async_url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            projects = (
                await conn.execute(
                    text(f'SELECT id, name FROM "{SCHEMA}".projects WHERE user_id = :user_id'),  # noqa: S608
                    {"user_id": user_id},
                )
            ).fetchall()
            assert len(projects) == 1
            assert projects[0][1] == "Входящие"

            task = (
                await conn.execute(
                    text(f'SELECT project_id FROM "{SCHEMA}".tasks WHERE title = :title'),  # noqa: S608
                    {"title": "Мигрированная задача"},
                )
            ).fetchone()
            assert task is not None
            assert task[0] == projects[0][0]
    finally:
        await engine.dispose()


def test_migration_0003_backfills_existing_tasks_into_inbox(migration_url: str) -> None:
    async_url = migration_url.replace("postgresql+psycopg2://", "postgresql+asyncpg://", 1)

    _upgrade(async_url, "0002")
    user_id = asyncio.run(_insert_user_and_task(async_url))
    _upgrade(async_url, "head")
    asyncio.run(_verify(async_url, user_id))
