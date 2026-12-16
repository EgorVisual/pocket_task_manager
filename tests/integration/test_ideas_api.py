from httpx import AsyncClient


async def test_create_idea_defaults(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await client.post(
        "/api/v1/ideas",
        json={"text": "Идея", "source": "ui"},
        headers=auth_headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["text"] == "Идея"
    assert body["source"] == "ui"
    assert body["status"] == "new"
    assert body["project_id"] is None
    assert body["voice_transcript"] is None


async def test_create_idea_with_project(
    client: AsyncClient,
    auth_headers: dict[str, str],
    project_id: int,
) -> None:
    response = await client.post(
        "/api/v1/ideas",
        json={"text": "Идея проекта", "source": "ui", "project_id": project_id},
        headers=auth_headers,
    )

    assert response.status_code == 201
    assert response.json()["project_id"] == project_id


async def test_create_idea_with_empty_text_is_rejected(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await client.post(
        "/api/v1/ideas",
        json={"text": "   ", "source": "ui"},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_create_idea_with_invalid_source_is_rejected(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await client.post(
        "/api/v1/ideas",
        json={"text": "Идея", "source": "email"},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_list_ideas_shows_created(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    await client.post("/api/v1/ideas", json={"text": "Первая", "source": "ui"}, headers=auth_headers)
    await client.post("/api/v1/ideas", json={"text": "Вторая", "source": "tg"}, headers=auth_headers)

    response = await client.get("/api/v1/ideas", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["text"] == "Вторая"
    assert body[1]["text"] == "Первая"


async def test_ideas_require_auth(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/ideas")).status_code == 401
    assert (await client.post("/api/v1/ideas", json={"text": "x", "source": "ui"})).status_code == 401


async def test_user_cannot_access_other_users_ideas(client: AsyncClient) -> None:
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

    await client.post("/api/v1/ideas", json={"text": "Идея A", "source": "ui"}, headers=headers_a)

    list_b = (await client.get("/api/v1/ideas", headers=headers_b)).json()
    assert list_b == []
