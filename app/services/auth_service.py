from datetime import datetime, timezone, timedelta

import jwt
from pwdlib import PasswordHash

from domain.user import User
from services.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from repositories.user_repository import UserRepository


class AuthService:
    def __init__(
        self,
        repository: UserRepository,
        jwt_secret: str,
        jwt_algorithm: str = "HS256",
        jwt_expires_minutes: int = 60,
    ) -> None:
        self._repository = repository
        self._jwt_secret = jwt_secret
        self._jwt_algorithm = jwt_algorithm
        self._jwt_expires_minutes = jwt_expires_minutes
        self._password_hash = PasswordHash.recommended()

    async def register(self, email: str, password: str) -> User:
        if await self._repository.get_by_email(email) is not None:
            raise EmailAlreadyExistsError("Пользователь с таким email уже зарегистрирован")  # noqa: RUF001
        user = User(id=0, email=email, password_hash=self._password_hash.hash(password))
        return await self._repository.create(user)

    async def login(self, email: str, password: str) -> str:
        user = await self._repository.get_by_email(email)
        if user is None or not self._password_hash.verify(password, user.password_hash):
            raise InvalidCredentialsError("Неверный email или пароль")
        return self._issue_token(user)

    async def authenticate(self, token: str) -> User:
        try:
            payload = jwt.decode(token, self._jwt_secret, algorithms=[self._jwt_algorithm])
        except jwt.PyJWTError:
            raise InvalidCredentialsError("Недействительный токен") from None
        subject = payload.get("sub")
        if subject is None:
            raise InvalidCredentialsError("Недействительный токен")
        try:
            user_id = int(subject)
        except (TypeError, ValueError):
            raise InvalidCredentialsError("Недействительный токен") from None
        user = await self._repository.get_by_id(user_id)
        if user is None:
            raise InvalidCredentialsError("Недействительный токен")
        return user

    def _issue_token(self, user: User) -> str:
        now = datetime.now(timezone.utc)
        expires = now + timedelta(minutes=self._jwt_expires_minutes)
        payload = {"sub": str(user.id), "exp": expires}
        return jwt.encode(payload, self._jwt_secret, algorithm=self._jwt_algorithm)
