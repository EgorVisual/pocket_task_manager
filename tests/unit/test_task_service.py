from typing import cast
from datetime import datetime

import pytest

from domain.task import Task, TaskStatus
from services.exceptions import InvalidTitleError, TaskNotFoundError
from services.task_service import TaskService
from repositories.task_repository import TaskRepository


class FakeTaskRepository(TaskRepository):
    def __init__(self) -> None:
        self._tasks: dict[int, Task] = {}
        self._next_id = 1

    def add(self, task: Task) -> Task:
        task.id = self._next_id
        self._next_id += 1
        self._tasks[task.id] = task
        return task

    def get(self, task_id: int) -> Task | None:
        return self._tasks.get(task_id)

    def list(self) -> list[Task]:
        return list(self._tasks.values())

    def update(self, task: Task) -> Task:
        self._tasks[task.id] = task
        return task


@pytest.fixture
def service() -> TaskService:
    return TaskService(FakeTaskRepository())


def test_create_task_defaults_to_todo(service: TaskService) -> None:
    result = service.create_task("Купить молоко")

    assert result["title"] == "Купить молоко"
    assert result["status"] == TaskStatus.TODO.value
    assert isinstance(result["id"], int)
    assert isinstance(result["created_at"], datetime)
    assert isinstance(result["updated_at"], datetime)


def test_create_task_rejects_empty_title(service: TaskService) -> None:
    with pytest.raises(InvalidTitleError, match="обязательно"):
        service.create_task("")

    with pytest.raises(InvalidTitleError, match="обязательно"):
        service.create_task("   ")


def test_create_task_strips_title(service: TaskService) -> None:
    result = service.create_task("  Купить молоко  ")

    assert result["title"] == "Купить молоко"


def test_list_tasks_returns_created_tasks(service: TaskService) -> None:
    service.create_task("Первая")
    service.create_task("Вторая")

    tasks = service.list_tasks()

    assert len(tasks) == 2


def test_change_status_updates_task(service: TaskService) -> None:
    created = service.create_task("Задача")

    result = service.change_status(cast(int, created["id"]), TaskStatus.IN_PROGRESS)

    assert result["status"] == TaskStatus.IN_PROGRESS.value


def test_change_status_unknown_task_raises(service: TaskService) -> None:
    with pytest.raises(TaskNotFoundError, match="не найдена"):
        service.change_status(999, TaskStatus.DONE)
