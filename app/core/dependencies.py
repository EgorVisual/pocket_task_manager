from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_session
from services.task_service import TaskService
from repositories.task_repository import SqlAlchemyTaskRepository


async def get_task_service(session: AsyncSession = Depends(get_session)) -> TaskService:  # noqa: B008
    return TaskService(SqlAlchemyTaskRepository(session))
