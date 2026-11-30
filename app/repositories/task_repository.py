from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Task as TaskModel
from domain.task import Task, TaskStatus
from services.exceptions import TaskNotFoundError


class TaskRepository(ABC):
    @abstractmethod
    async def add(self, task: Task) -> Task:
        raise NotImplementedError

    @abstractmethod
    async def get(self, task_id: int) -> Task | None:
        raise NotImplementedError

    @abstractmethod
    async def list(self) -> list[Task]:
        raise NotImplementedError

    @abstractmethod
    async def update(self, task: Task) -> Task:
        raise NotImplementedError


class SqlAlchemyTaskRepository(TaskRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, task: Task) -> Task:
        row = TaskModel(
            title=task.title,
            status=task.status.value,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )
        self._session.add(row)
        await self._session.flush()
        return self._to_domain(row)

    async def get(self, task_id: int) -> Task | None:
        row = await self._session.get(TaskModel, task_id)
        return self._to_domain(row) if row is not None else None

    async def list(self) -> list[Task]:
        result = await self._session.execute(select(TaskModel).order_by(TaskModel.id.desc()))
        return [self._to_domain(row) for row in result.scalars().all()]

    async def update(self, task: Task) -> Task:
        row = await self._session.get(TaskModel, task.id)
        if row is None:
            raise TaskNotFoundError("Задача не найдена")
        row.title = task.title
        row.status = task.status.value
        row.updated_at = task.updated_at
        await self._session.flush()
        return self._to_domain(row)

    @staticmethod
    def _to_domain(row: TaskModel) -> Task:
        return Task(
            id=row.id,
            title=row.title,
            status=TaskStatus(row.status),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
