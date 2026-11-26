from collections.abc import Iterator

from main import app
import pytest
from fastapi.testclient import TestClient

from core.dependencies import get_task_service
from services.task_service import TaskService
from repositories.task_repository import InMemoryTaskRepository


@pytest.fixture
def client() -> Iterator[TestClient]:
    repository = InMemoryTaskRepository()
    app.dependency_overrides[get_task_service] = lambda: TaskService(repository)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_create_task_defaults_to_todo(client: TestClient) -> None:
    response = client.post("/api/v1/tasks", json={"title": "Купить молоко"})

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Купить молоко"
    assert body["status"] == "к выполнению"


def test_create_task_with_empty_title_is_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/tasks", json={"title": ""})

    assert response.status_code == 422
    assert response.json()["detail"] == "Название задачи обязательно"


def test_list_tasks_shows_statuses(client: TestClient) -> None:
    client.post("/api/v1/tasks", json={"title": "Первая"})
    client.post("/api/v1/tasks", json={"title": "Вторая"})

    response = client.get("/api/v1/tasks")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["title"] == "Вторая"
    assert body[1]["title"] == "Первая"


def test_change_status_to_in_progress(client: TestClient) -> None:
    created = client.post("/api/v1/tasks", json={"title": "Задача"}).json()

    response = client.patch(f"/api/v1/tasks/{created['id']}/status", json={"status": "в работе"})

    assert response.status_code == 200
    assert response.json()["status"] == "в работе"


def test_change_status_to_done(client: TestClient) -> None:
    created = client.post("/api/v1/tasks", json={"title": "Задача"}).json()

    response = client.patch(f"/api/v1/tasks/{created['id']}/status", json={"status": "выполнена"})

    assert response.status_code == 200
    assert response.json()["status"] == "выполнена"


def test_change_status_unknown_task_returns_404(client: TestClient) -> None:
    response = client.patch("/api/v1/tasks/999/status", json={"status": "в работе"})

    assert response.status_code == 404


def test_change_status_with_invalid_value_returns_422(client: TestClient) -> None:
    created = client.post("/api/v1/tasks", json={"title": "Задача"}).json()

    response = client.patch(f"/api/v1/tasks/{created['id']}/status", json={"status": "неизвестный"})

    assert response.status_code == 422


def test_in_memory_storage_resets_with_fresh_repository() -> None:
    service = TaskService(InMemoryTaskRepository())
    service.create_task("Задача")

    fresh_repository = InMemoryTaskRepository()

    assert fresh_repository.list() == []
