from typing import cast
from datetime import datetime

import pytest

from domain.task import Task, TaskStatus
from domain.project import Project
from services.exceptions import InvalidTitleError, TaskNotFoundError, ProjectNotFoundError
from services.task_service import TaskService
from repositories.task_repository import TaskRepository
from repositories.project_repository import ProjectRepository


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

    async def list(self, user_id: int, project_id: int | None = None) -> list[Task]:
        tasks = [task for task in self._tasks.values() if task.user_id == user_id]
        if project_id is not None:
            tasks = [task for task in tasks if task.project_id == project_id]
        return tasks

    async def update(self, task: Task) -> Task:
        self._tasks[task.id] = task
        return task


class FakeProjectRepository(ProjectRepository):
    def __init__(self) -> None:
        self._projects: dict[int, Project] = {}
        self._next_id = 1

    def add_project(self, user_id: int, name: str) -> Project:
        project = Project(
            id=self._next_id,
            user_id=user_id,
            name=name,
            description=None,
            board_config=[status.value for status in TaskStatus],
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
        self._next_id += 1
        self._projects[project.id] = project
        return project

    async def get(self, project_id: int, user_id: int) -> Project | None:
        project = self._projects.get(project_id)
        if project is not None and project.user_id == user_id:
            return project
        return None

    async def create(self, project: Project) -> Project:
        raise NotImplementedError

    async def list_all(self, user_id: int) -> list[Project]:
        raise NotImplementedError

    async def update(self, project: Project) -> Project:
        raise NotImplementedError

    async def update_board_config(self, project_id: int, user_id: int, board_config: list[str]) -> Project:
        raise NotImplementedError

    async def delete(self, project_id: int, user_id: int) -> None:
        raise NotImplementedError


@pytest.fixture
def project_repo() -> FakeProjectRepository:
    return FakeProjectRepository()


@pytest.fixture
def projects(project_repo: FakeProjectRepository) -> dict[str, int]:
    return {
        "inbox": project_repo.add_project(USER_ID, "Входящие").id,
        "personal": project_repo.add_project(USER_ID, "Личное").id,
    }


@pytest.fixture
def service(project_repo: FakeProjectRepository) -> TaskService:
    return TaskService(FakeTaskRepository(), project_repo)


async def test_create_task_defaults_to_todo(service: TaskService, projects: dict[str, int]) -> None:
    result = await service.create_task(USER_ID, "Купить молоко", projects["inbox"])

    assert result["title"] == "Купить молоко"
    assert result["status"] == TaskStatus.TODO.value
    assert result["project_id"] == projects["inbox"]
    assert isinstance(result["id"], int)
    assert isinstance(result["created_at"], datetime)
    assert isinstance(result["updated_at"], datetime)


async def test_create_task_rejects_empty_title(service: TaskService, projects: dict[str, int]) -> None:
    with pytest.raises(InvalidTitleError, match="обязательно"):
        await service.create_task(USER_ID, "", projects["inbox"])

    with pytest.raises(InvalidTitleError, match="обязательно"):
        await service.create_task(USER_ID, "   ", projects["inbox"])


async def test_create_task_strips_title(service: TaskService, projects: dict[str, int]) -> None:
    result = await service.create_task(USER_ID, "  Купить молоко  ", projects["inbox"])

    assert result["title"] == "Купить молоко"


async def test_create_task_in_unknown_project_raises(service: TaskService) -> None:
    with pytest.raises(ProjectNotFoundError, match="не найден"):
        await service.create_task(USER_ID, "Задача", 999)


async def test_create_task_in_other_users_project_raises(
    service: TaskService,
    project_repo: FakeProjectRepository,
) -> None:
    other_project = project_repo.add_project(2, "Чужой проект")

    with pytest.raises(ProjectNotFoundError, match="не найден"):
        await service.create_task(USER_ID, "Задача", other_project.id)


async def test_list_tasks_returns_created_tasks(service: TaskService, projects: dict[str, int]) -> None:
    await service.create_task(USER_ID, "Первая", projects["inbox"])
    await service.create_task(USER_ID, "Вторая", projects["inbox"])

    tasks = await service.list_tasks(USER_ID)

    assert len(tasks) == 2


async def test_list_tasks_filters_by_project(service: TaskService, projects: dict[str, int]) -> None:
    await service.create_task(USER_ID, "Первая", projects["inbox"])
    await service.create_task(USER_ID, "Вторая", projects["personal"])

    inbox_tasks = await service.list_tasks(USER_ID, projects["inbox"])

    assert [task["title"] for task in inbox_tasks] == ["Первая"]
    assert len(await service.list_tasks(USER_ID)) == 2


async def test_change_status_updates_task(service: TaskService, projects: dict[str, int]) -> None:
    created = await service.create_task(USER_ID, "Задача", projects["inbox"])

    result = await service.change_status(USER_ID, cast(int, created["id"]), TaskStatus.IN_PROGRESS)

    assert result["status"] == TaskStatus.IN_PROGRESS.value


async def test_change_status_unknown_task_raises(service: TaskService) -> None:
    with pytest.raises(TaskNotFoundError, match="не найдена"):
        await service.change_status(USER_ID, 999, TaskStatus.DONE)
