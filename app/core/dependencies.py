from http import HTTPStatus

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_session
from core.config import SETTINGS
from domain.user import User
from services.exceptions import InvalidCredentialsError
from services.auth_service import AuthService
from services.idea_service import IdeaService
from services.task_service import TaskService
from services.project_service import ProjectService
from repositories.idea_repository import SqlAlchemyIdeaRepository
from repositories.task_repository import SqlAlchemyTaskRepository
from repositories.user_repository import SqlAlchemyUserRepository
from repositories.project_repository import SqlAlchemyProjectRepository
from services.telegram_binding_service import TelegramBindingService
from repositories.telegram_binding_repository import SqlAlchemyTelegramBindingRepository


_bearer_scheme = HTTPBearer(auto_error=False)


async def get_task_service(session: AsyncSession = Depends(get_session)) -> TaskService:  # noqa: B008
    return TaskService(SqlAlchemyTaskRepository(session), SqlAlchemyProjectRepository(session))


async def get_project_service(session: AsyncSession = Depends(get_session)) -> ProjectService:  # noqa: B008
    return ProjectService(SqlAlchemyProjectRepository(session))


async def get_idea_service(session: AsyncSession = Depends(get_session)) -> IdeaService:  # noqa: B008
    return IdeaService(SqlAlchemyIdeaRepository(session))


async def get_auth_service(session: AsyncSession = Depends(get_session)) -> AuthService:  # noqa: B008
    return AuthService(
        SqlAlchemyUserRepository(session),
        jwt_secret=SETTINGS.jwt_secret.get_secret_value(),
        jwt_algorithm=SETTINGS.jwt_algorithm,
        jwt_expires_minutes=SETTINGS.jwt_expires_minutes,
    )


async def get_telegram_binding_service(
    session: AsyncSession = Depends(get_session),  # noqa: B008
) -> TelegramBindingService:
    return TelegramBindingService(SqlAlchemyTelegramBindingRepository(session))


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),  # noqa: B008
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Не авторизован",  # noqa: RUF001
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return await auth_service.authenticate(credentials.credentials)
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Не авторизован",  # noqa: RUF001
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
