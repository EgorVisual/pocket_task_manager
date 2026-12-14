from http import HTTPStatus

from fastapi import Depends, APIRouter, HTTPException

from domain.user import User
from core.dependencies import get_current_user, get_project_service
from services.exceptions import (
    ProjectNotFoundError,
    InvalidBoardConfigError,
    InvalidProjectNameError,
    DuplicateProjectNameError,
)
from api.v1.schemas.project import ProjectRead, ProjectCreate, ProjectUpdate, BoardConfigUpdate
from services.project_service import ProjectService


router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", status_code=HTTPStatus.CREATED, response_model=ProjectRead)
async def create_project(
    payload: ProjectCreate,
    service: ProjectService = Depends(get_project_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> ProjectRead:
    try:
        project = await service.create_project(
            current_user.id,
            payload.name,
            payload.description,
            payload.domain_brief,
            payload.repo_url,
        )
    except InvalidProjectNameError:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail="Название проекта обязательно",
        ) from None
    except DuplicateProjectNameError:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="Проект с таким названием уже существует",  # noqa: RUF001
        ) from None
    return ProjectRead.model_validate(project)


@router.get("", status_code=HTTPStatus.OK, response_model=list[ProjectRead])
async def list_projects(
    service: ProjectService = Depends(get_project_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[ProjectRead]:
    return [ProjectRead.model_validate(item) for item in await service.list_projects(current_user.id)]


@router.patch("/{project_id}", status_code=HTTPStatus.OK, response_model=ProjectRead)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    service: ProjectService = Depends(get_project_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> ProjectRead:
    try:
        project = await service.update_project(
            current_user.id,
            project_id,
            payload.name,
            payload.description,
            payload.domain_brief,
            payload.repo_url,
        )
    except ProjectNotFoundError:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail="Проект не найден") from None
    except InvalidProjectNameError:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail="Название проекта обязательно",
        ) from None
    except DuplicateProjectNameError:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="Проект с таким названием уже существует",  # noqa: RUF001
        ) from None
    return ProjectRead.model_validate(project)


@router.delete("/{project_id}", status_code=HTTPStatus.NO_CONTENT)
async def delete_project(
    project_id: int,
    service: ProjectService = Depends(get_project_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> None:
    try:
        await service.delete_project(current_user.id, project_id)
    except ProjectNotFoundError:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail="Проект не найден") from None


@router.put("/{project_id}/board-config", status_code=HTTPStatus.OK, response_model=ProjectRead)
async def update_board_config(
    project_id: int,
    payload: BoardConfigUpdate,
    service: ProjectService = Depends(get_project_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> ProjectRead:
    try:
        project = await service.update_board_config(
            current_user.id,
            project_id,
            [status.value for status in payload.board_config],
        )
    except ProjectNotFoundError:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail="Проект не найден") from None
    except InvalidBoardConfigError as exc:
        raise HTTPException(status_code=HTTPStatus.UNPROCESSABLE_ENTITY, detail=str(exc)) from None
    return ProjectRead.model_validate(project)
