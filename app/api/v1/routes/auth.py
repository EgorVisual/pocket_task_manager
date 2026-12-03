from http import HTTPStatus

from fastapi import Depends, APIRouter, HTTPException

from core.dependencies import get_auth_service
from api.v1.schemas.auth import Token, UserRead, UserLogin, UserRegister
from services.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from services.auth_service import AuthService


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
