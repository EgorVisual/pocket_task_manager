from datetime import datetime

from domain.task import Task, TaskStatus
from services.exceptions import InvalidTitleError, TaskNotFoundError, ProjectNotFoundError
from repositories.task_repository import TaskRepository
from repositories.project_repository import ProjectRepository


class TaskService:
    def __init__(self, repository: TaskRepository, project_repository: ProjectRepository) -> None:
        self._repository = repository
        self._project_repository = project_repository

    async def create_task(self, user_id: int, title: str, project_id: int) -> dict[str, object]:
        if not title.strip():
            raise InvalidTitleError("Название задачи обязательно")
        project = await self._project_repository.get(project_id, user_id)
        if project is None:
            raise ProjectNotFoundError("Проект не найден")
        now = datetime.now()
        task = Task(
            id=0,
            user_id=user_id,
            project_id=project_id,
            title=title.strip(),
            status=TaskStatus.TODO,
            created_at=now,
            updated_at=now,
        )
        return self._to_dict(await self._repository.add(task))

    async def list_tasks(self, user_id: int, project_id: int | None = None) -> list[dict[str, object]]:
        return [self._to_dict(task) for task in await self._repository.list(user_id, project_id)]

    async def get_task(self, user_id: int, task_id: int) -> dict[str, object]:
        task = await self._repository.get(task_id, user_id)
        if task is None:
            raise TaskNotFoundError("Задача не найдена")
        return self._to_dict(task)

    async def change_status(self, user_id: int, task_id: int, status: TaskStatus) -> dict[str, object]:
        task = await self._repository.get(task_id, user_id)
        if task is None:
            raise TaskNotFoundError("Задача не найдена")
        task.status = status
        task.updated_at = datetime.now()
        return self._to_dict(await self._repository.update(task))

    @staticmethod
    def _to_dict(task: Task) -> dict[str, object]:
        return {
            "id": task.id,
            "project_id": task.project_id,
            "title": task.title,
            "status": task.status.value,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
        }
