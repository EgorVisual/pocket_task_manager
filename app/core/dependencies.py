from services.task_service import TaskService
from repositories.task_repository import InMemoryTaskRepository


_repository = InMemoryTaskRepository()


def get_task_service() -> TaskService:
    return TaskService(_repository)
