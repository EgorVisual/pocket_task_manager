from http import HTTPStatus

from fastapi import Depends, APIRouter, HTTPException

from domain.user import User
from core.dependencies import get_auth_service, get_current_user, get_telegram_binding_service
from api.v1.schemas.auth import Token, UserRead, UserLogin, UserRegister, TelegramBindCodeRead
from services.exceptions import EmailAlreadyExistsError, InvalidCredentialsError, TelegramBindRateLimitError
from services.auth_service import AuthService
from services.telegram_binding_service import CODE_TTL_MINUTES, TelegramBindingService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=HTTPStatus.CREATED, response_model=UserRead)
async def register(
    payload: UserRegister,
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> UserRead:
    try:
        user = await auth_service.register(payload.email, payload.password)
    except EmailAlreadyExistsError:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="Пользователь с таким email уже зарегистрирован",  # noqa: RUF001
        ) from None
    return UserRead(id=user.id, email=user.email)


@router.post("/login", status_code=HTTPStatus.OK, response_model=Token)
async def login(
    payload: UserLogin,
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> Token:
    try:
        access_token = await auth_service.login(payload.email, payload.password)
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return Token(access_token=access_token)


@router.post("/telegram-code", status_code=HTTPStatus.CREATED, response_model=TelegramBindCodeRead)
async def generate_telegram_code(
    service: TelegramBindingService = Depends(get_telegram_binding_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> TelegramBindCodeRead:
    try:
        code = await service.generate_code(current_user.id)
    except TelegramBindRateLimitError:
        raise HTTPException(
            status_code=HTTPStatus.TOO_MANY_REQUESTS,
            detail="Слишком много запросов кода, попробуйте позже",
        ) from None
    return TelegramBindCodeRead(code=code, expires_in_seconds=CODE_TTL_MINUTES * 60)


@router.delete("/telegram", status_code=HTTPStatus.NO_CONTENT)
async def unbind_telegram(
    service: TelegramBindingService = Depends(get_telegram_binding_service),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> None:
    await service.unbind(current_user.id)
