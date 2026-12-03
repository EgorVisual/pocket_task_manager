from http import HTTPStatus

from fastapi import Depends, APIRouter, HTTPException

from domain.user import User
from core.dependencies import get_current_user, get_task_service
from api.v1.schemas.task import TaskRead, TaskCreate, TaskStatusUpdate
from services.exceptions import InvalidTitleError, TaskNotFoundError
from services.task_service import TaskService


router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", status_code=HTTPStatus.CREATED, response_model=TaskRead)
async def create_task(
    payload: TaskCreate,
    service: TaskService = Depends(get_task_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TaskRead:
    try:
        return TaskRead.model_validate(await service.create_task(current_user.id, payload.title))
    except InvalidTitleError:
        raise HTTPException(status_code=HTTPStatus.UNPROCESSABLE_ENTITY, detail="Название задачи обязательно") from None


@router.get("", status_code=HTTPStatus.OK, response_model=list[TaskRead])
async def list_tasks(
    service: TaskService = Depends(get_task_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[TaskRead]:
    return [TaskRead.model_validate(item) for item in await service.list_tasks(current_user.id)]


@router.patch("/{task_id}/status", status_code=HTTPStatus.OK, response_model=TaskRead)
async def change_status(
    task_id: int,
    payload: TaskStatusUpdate,
    service: TaskService = Depends(get_task_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TaskRead:
    try:
        return TaskRead.model_validate(await service.change_status(current_user.id, task_id, payload.status))
    except TaskNotFoundError:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail="Задача не найдена") from None
