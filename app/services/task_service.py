from datetime import datetime

from domain.task import Task, TaskStatus
from services.exceptions import InvalidTitleError, TaskNotFoundError
from repositories.task_repository import TaskRepository


class TaskService:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    async def create_task(self, user_id: int, title: str) -> dict[str, object]:
        if not title.strip():
            raise InvalidTitleError("Название задачи обязательно")
        now = datetime.now()
        task = Task(id=0, user_id=user_id, title=title.strip(), status=TaskStatus.TODO, created_at=now, updated_at=now)
        return self._to_dict(await self._repository.add(task))

    async def list_tasks(self, user_id: int) -> list[dict[str, object]]:
        return [self._to_dict(task) for task in await self._repository.list(user_id)]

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
            "title": task.title,
            "status": task.status.value,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
        }
