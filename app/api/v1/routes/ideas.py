from http import HTTPStatus

from fastapi import Depends, APIRouter, HTTPException

from domain.user import User
from core.dependencies import get_current_user, get_idea_service
from api.v1.schemas.idea import IdeaRead, IdeaCreate
from services.exceptions import InvalidIdeaTextError
from services.idea_service import IdeaService


router = APIRouter(prefix="/ideas", tags=["ideas"])


@router.post("", status_code=HTTPStatus.CREATED, response_model=IdeaRead)
async def create_idea(
    payload: IdeaCreate,
    service: IdeaService = Depends(get_idea_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> IdeaRead:
    try:
        idea = await service.create_idea(
            current_user.id,
            payload.text,
            payload.source,
            payload.project_id,
            payload.voice_transcript,
        )
    except InvalidIdeaTextError:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail="Текст идеи обязателен",
        ) from None
    return IdeaRead.model_validate(idea)


@router.get("", status_code=HTTPStatus.OK, response_model=list[IdeaRead])
async def list_ideas(
    service: IdeaService = Depends(get_idea_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[IdeaRead]:
    return [IdeaRead.model_validate(item) for item in await service.list_ideas(current_user.id)]
