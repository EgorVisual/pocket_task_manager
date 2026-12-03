from typing import cast
from datetime import datetime

import pytest

from domain.task import Task, TaskStatus
from services.exceptions import InvalidTitleError, TaskNotFoundError
from services.task_service import TaskService
from repositories.task_repository import TaskRepository


USER_ID = 1


class FakeTaskRepository(TaskRepository):
    def __init__(self) -> None:
        self._tasks: dict[int, Task] = {}
        self._next_id = 1

    async def add(self, task: Task) -> Task:
        task.id = self._next_id
        self._next_id += 1
        self._tasks[task.id] = task
        return task

    async def get(self, task_id: int, user_id: int) -> Task | None:
        task = self._tasks.get(task_id)
        if task is not None and task.user_id == user_id:
            return task
        return None

    async def list(self, user_id: int) -> list[Task]:
        return [task for task in self._tasks.values() if task.user_id == user_id]

    async def update(self, task: Task) -> Task:
        self._tasks[task.id] = task
        return task


@pytest.fixture
def service() -> TaskService:
    return TaskService(FakeTaskRepository())


async def test_create_task_defaults_to_todo(service: TaskService) -> None:
    result = await service.create_task(USER_ID, "Купить молоко")

    assert result["title"] == "Купить молоко"
    assert result["status"] == TaskStatus.TODO.value
    assert isinstance(result["id"], int)
    assert isinstance(result["created_at"], datetime)
    assert isinstance(result["updated_at"], datetime)


async def test_create_task_rejects_empty_title(service: TaskService) -> None:
    with pytest.raises(InvalidTitleError, match="обязательно"):
        await service.create_task(USER_ID, "")

    with pytest.raises(InvalidTitleError, match="обязательно"):
        await service.create_task(USER_ID, "   ")


async def test_create_task_strips_title(service: TaskService) -> None:
    result = await service.create_task(USER_ID, "  Купить молоко  ")

    assert result["title"] == "Купить молоко"


async def test_list_tasks_returns_created_tasks(service: TaskService) -> None:
    await service.create_task(USER_ID, "Первая")
    await service.create_task(USER_ID, "Вторая")

    tasks = await service.list_tasks(USER_ID)

    assert len(tasks) == 2


async def test_change_status_updates_task(service: TaskService) -> None:
    created = await service.create_task(USER_ID, "Задача")

    result = await service.change_status(USER_ID, cast(int, created["id"]), TaskStatus.IN_PROGRESS)

    assert result["status"] == TaskStatus.IN_PROGRESS.value


async def test_change_status_unknown_task_raises(service: TaskService) -> None:
    with pytest.raises(TaskNotFoundError, match="не найдена"):
        await service.change_status(USER_ID, 999, TaskStatus.DONE)
