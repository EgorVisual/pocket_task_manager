from httpx import AsyncClient


async def test_create_project(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post(
        "/api/v1/projects",
        json={"name": "Работа", "description": "Задачи по работе"},
        headers=auth_headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Работа"
    assert body["description"] == "Задачи по работе"
    assert body["board_config"] == ["к выполнению", "в работе", "выполнена"]


async def test_create_project_with_empty_name_rejected(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post("/api/v1/projects", json={"name": "   "}, headers=auth_headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Название проекта обязательно"


async def test_create_duplicate_project_name_rejected(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    await client.post("/api/v1/projects", json={"name": "Работа"}, headers=auth_headers)

    response = await client.post("/api/v1/projects", json={"name": "Работа"}, headers=auth_headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "Проект с таким названием уже существует"  # noqa: RUF001


async def test_list_projects(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    await client.post("/api/v1/projects", json={"name": "Первый"}, headers=auth_headers)
    await client.post("/api/v1/projects", json={"name": "Второй"}, headers=auth_headers)

    response = await client.get("/api/v1/projects", headers=auth_headers)

    assert response.status_code == 200
    assert [project["name"] for project in response.json()] == ["Первый", "Второй"]


async def test_update_project(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    created = (await client.post("/api/v1/projects", json={"name": "Старое"}, headers=auth_headers)).json()

    response = await client.patch(
        f"/api/v1/projects/{created['id']}",
        json={"name": "Новое", "description": "Описание"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Новое"
    assert response.json()["description"] == "Описание"


async def test_update_project_unknown_returns_404(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.patch("/api/v1/projects/999", json={"name": "x"}, headers=auth_headers)

    assert response.status_code == 404


async def test_delete_project_cascades_tasks(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    project = (await client.post("/api/v1/projects", json={"name": "Проект"}, headers=auth_headers)).json()
    await client.post("/api/v1/tasks", json={"title": "Задача", "project_id": project["id"]}, headers=auth_headers)

    response = await client.delete(f"/api/v1/projects/{project['id']}", headers=auth_headers)

    assert response.status_code == 204

    tasks = (await client.get(f"/api/v1/tasks?project_id={project['id']}", headers=auth_headers)).json()
    assert tasks == []
    projects = (await client.get("/api/v1/projects", headers=auth_headers)).json()
    assert projects == []


async def test_delete_project_unknown_returns_404(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.delete("/api/v1/projects/999", headers=auth_headers)

    assert response.status_code == 404


async def test_projects_require_auth(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/projects")).status_code == 401
    assert (await client.post("/api/v1/projects", json={"name": "x"})).status_code == 401


async def test_user_cannot_access_other_users_project(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    project_a = (await client.post("/api/v1/projects", json={"name": "Проект A"}, headers=auth_headers)).json()

    await client.post("/api/v1/auth/register", json={"email": "b@example.com", "password": "password123"})
    token_b = (
        await client.post("/api/v1/auth/login", json={"email": "b@example.com", "password": "password123"})
    ).json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    list_b = (await client.get("/api/v1/projects", headers=headers_b)).json()
    assert list_b == []

    assert (
        await client.patch(f"/api/v1/projects/{project_a['id']}", json={"name": "x"}, headers=headers_b)
    ).status_code == 404
    assert (await client.delete(f"/api/v1/projects/{project_a['id']}", headers=headers_b)).status_code == 404


async def test_update_board_config(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    project = (await client.post("/api/v1/projects", json={"name": "Проект"}, headers=auth_headers)).json()

    response = await client.put(
        f"/api/v1/projects/{project['id']}/board-config",
        json={"board_config": ["в работе", "к выполнению"]},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["board_config"] == ["в работе", "к выполнению"]


async def test_update_board_config_empty_rejected(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    project = (await client.post("/api/v1/projects", json={"name": "Проект"}, headers=auth_headers)).json()

    response = await client.put(
        f"/api/v1/projects/{project['id']}/board-config",
        json={"board_config": []},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_update_board_config_duplicates_rejected(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    project = (await client.post("/api/v1/projects", json={"name": "Проект"}, headers=auth_headers)).json()

    response = await client.put(
        f"/api/v1/projects/{project['id']}/board-config",
        json={"board_config": ["в работе", "в работе"]},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_update_board_config_unknown_status_rejected(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    project = (await client.post("/api/v1/projects", json={"name": "Проект"}, headers=auth_headers)).json()

    response = await client.put(
        f"/api/v1/projects/{project['id']}/board-config",
        json={"board_config": ["неизвестный"]},
        headers=auth_headers,
    )

    assert response.status_code == 422


async def test_create_project_with_passport(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post(
        "/api/v1/projects",
        json={
            "name": "Работа",
            "domain_brief": "Бриф проекта",
            "repo_url": "https://github.com/example/repo",
        },
        headers=auth_headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["domain_brief"] == "Бриф проекта"
    assert body["repo_url"] == "https://github.com/example/repo"


async def test_create_project_passport_is_optional(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post("/api/v1/projects", json={"name": "Работа"}, headers=auth_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["domain_brief"] is None
    assert body["repo_url"] is None


async def test_update_project_passport_keeps_tasks(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    project = (await client.post("/api/v1/projects", json={"name": "Проект"}, headers=auth_headers)).json()
    await client.post("/api/v1/tasks", json={"title": "Задача", "project_id": project["id"]}, headers=auth_headers)

    response = await client.patch(
        f"/api/v1/projects/{project['id']}",
        json={
            "name": "Проект",
            "domain_brief": "Обновлённый бриф",
            "repo_url": "https://github.com/example/repo",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["domain_brief"] == "Обновлённый бриф"
    assert body["repo_url"] == "https://github.com/example/repo"

    tasks = (await client.get(f"/api/v1/tasks?project_id={project['id']}", headers=auth_headers)).json()
    assert [task["title"] for task in tasks] == ["Задача"]


async def test_domain_brief_too_long_rejected(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post(
        "/api/v1/projects",
        json={"name": "Работа", "domain_brief": "x" * 2001},
        headers=auth_headers,
    )

    assert response.status_code == 422
    assert "2000" in str(response.json()["detail"])


async def test_repo_url_invalid_rejected(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post(
        "/api/v1/projects",
        json={"name": "Работа", "repo_url": "not-a-url"},
        headers=auth_headers,
    )

    assert response.status_code == 422
    assert "http" in str(response.json()["detail"])
