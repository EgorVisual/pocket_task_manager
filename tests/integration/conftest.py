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

TRUNCATE_ALL = text(
    f'TRUNCATE TABLE "{SETTINGS.database_schema}".telegram_bind_codes, '
    f'"{SETTINGS.database_schema}".ideas, '
    f'"{SETTINGS.database_schema}".tasks, '
    f'"{SETTINGS.database_schema}".projects, '
    f'"{SETTINGS.database_schema}".users RESTART IDENTITY CASCADE'
)

TEST_USER_EMAIL = "user@example.com"
TEST_USER_PASSWORD = "password123"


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
        await session.execute(TRUNCATE_ALL)
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client

    app.dependency_overrides.clear()


@pytest.fixture
async def auth_headers(client: AsyncClient) -> dict[str, str]:
    register_response = await client.post(
        "/api/v1/auth/register",
        json={"email": TEST_USER_EMAIL, "password": TEST_USER_PASSWORD},
    )
    assert register_response.status_code == 201

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": TEST_USER_EMAIL, "password": TEST_USER_PASSWORD},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def project_id(client: AsyncClient, auth_headers: dict[str, str]) -> int:
    response = await client.post(
        "/api/v1/projects",
        json={"name": "Входящие"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    return int(response.json()["id"])
