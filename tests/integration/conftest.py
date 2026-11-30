import os
import asyncio
from collections.abc import Iterator, AsyncIterator

from main import app
from httpx import AsyncClient, ASGITransport
import pytest
from sqlalchemy import text
from sqlalchemy.pool import NullPool
from sqlalchemy.engine import Connection
from sqlalchemy.schema import CreateSchema
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from testcontainers.community.postgres import PostgresContainer

from db.models import Base
from db.session import get_session
from core.config import SETTINGS


os.environ.setdefault("TESTCONTAINERS_RYUK_DISABLED", "true")

TRUNCATE_TASKS = text(f'TRUNCATE TABLE "{SETTINGS.database_schema}".tasks RESTART IDENTITY')


@pytest.fixture(scope="session")
def postgres_url() -> Iterator[str]:
    with PostgresContainer("postgres:16-alpine") as postgres:
        yield postgres.get_connection_url().replace("postgresql+psycopg2://", "postgresql+asyncpg://", 1)


@pytest.fixture(scope="session")
def engine(postgres_url: str) -> Iterator[AsyncEngine]:
    engine = create_async_engine(postgres_url, poolclass=NullPool)
    asyncio.run(_create_schema(engine))
    yield engine
    asyncio.run(engine.dispose())


def create_schema(connection: Connection) -> None:
    connection.execute(CreateSchema(SETTINGS.database_schema, if_not_exists=True))


async def _create_schema(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:
        await connection.run_sync(create_schema)
        await connection.run_sync(Base.metadata.create_all)


@pytest.fixture(scope="session")
def session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
async def client(session_factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncClient]:
    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session
            await session.commit()

    app.dependency_overrides[get_session] = override_get_session

    async with session_factory() as session:
        await session.execute(TRUNCATE_TASKS)
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client

    app.dependency_overrides.clear()
