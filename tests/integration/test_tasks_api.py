from collections.abc import AsyncIterator

from main import app
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from db.session import get_session
from core.config import SETTINGS


async def test_create_task_defaults_to_todo(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post("/api/v1/tasks", json={"title": "Купить молоко"}, headers=auth_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Купить молоко"
    assert body["status"] == "к выполнению"


async def test_create_task_with_empty_title_is_rejected(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post("/api/v1/tasks", json={"title": ""}, headers=auth_headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Название задачи обязательно"


async def test_list_tasks_shows_statuses(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    await client.post("/api/v1/tasks", json={"title": "Первая"}, headers=auth_headers)
    await client.post("/api/v1/tasks", json={"title": "Вторая"}, headers=auth_headers)

    response = await client.get("/api/v1/tasks", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["title"] == "Вторая"
    assert body[1]["title"] == "Первая"


async def test_change_status_to_in_progress(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    created = (await client.post("/api/v1/tasks", json={"title": "Задача"}, headers=auth_headers)).json()

    response = await client.patch(
        f"/api/v1/tasks/{created['id']}/status",
        json={"status": "в работе"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "в работе"


async def test_change_status_to_done(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    created = (await client.post("/api/v1/tasks", json={"title": "Задача"}, headers=auth_headers)).json()

    response = await client.patch(
        f"/api/v1/tasks/{created['id']}/status",
        json={"status": "выполнена"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "выполнена"


async def test_change_status_unknown_task_returns_404(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.patch("/api/v1/tasks/999/status", json={"status": "в работе"}, headers=auth_headers)

    assert response.status_code == 404


async def test_change_status_with_invalid_value_returns_422(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    created = (await client.post("/api/v1/tasks", json={"title": "Задача"}, headers=auth_headers)).json()

    response = await client.patch(
        f"/api/v1/tasks/{created['id']}/status",
        json={"status": "неизвестный"},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_tasks_require_auth(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/tasks")).status_code == 401
    assert (await client.post("/api/v1/tasks", json={"title": "x"})).status_code == 401


async def test_user_cannot_access_other_users_tasks(client: AsyncClient) -> None:
    await client.post("/api/v1/auth/register", json={"email": "a@example.com", "password": "password123"})
    token_a = (
        await client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "password123"})
    ).json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    await client.post("/api/v1/auth/register", json={"email": "b@example.com", "password": "password123"})
    token_b = (
        await client.post("/api/v1/auth/login", json={"email": "b@example.com", "password": "password123"})
    ).json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    created = (await client.post("/api/v1/tasks", json={"title": "Задача A"}, headers=headers_a)).json()

    list_b = (await client.get("/api/v1/tasks", headers=headers_b)).json()
    assert list_b == []

    response = await client.patch(
        f"/api/v1/tasks/{created['id']}/status",
        json={"status": "в работе"},
        headers=headers_b,
    )
    assert response.status_code == 404


async def test_data_survives_restart(postgres_url: str, engine: AsyncEngine) -> None:
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session
            await session.commit()

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)

    async with factory() as session:
        await session.execute(
            text(
                f'TRUNCATE TABLE "{SETTINGS.database_schema}".tasks, "{SETTINGS.database_schema}".users '
                "RESTART IDENTITY CASCADE"
            )
        )
        await session.commit()

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/api/v1/auth/register", json={"email": "persist@example.com", "password": "password123"})
        token = (
            await client.post("/api/v1/auth/login", json={"email": "persist@example.com", "password": "password123"})
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        created = (await client.post("/api/v1/tasks", json={"title": "Задача"}, headers=headers)).json()

    fresh_engine = create_async_engine(postgres_url, poolclass=NullPool)
    fresh_factory = async_sessionmaker(fresh_engine, expire_on_commit=False)

    async def override_fresh_session() -> AsyncIterator[AsyncSession]:
        async with fresh_factory() as session:
            yield session
            await session.commit()

    app.dependency_overrides[get_session] = override_fresh_session

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/tasks", headers=headers)

    app.dependency_overrides.clear()
    await fresh_engine.dispose()

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0] == created
