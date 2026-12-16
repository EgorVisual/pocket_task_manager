from abc import ABC, abstractmethod
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User as UserModel
from domain.user import User
from services.exceptions import EmailAlreadyExistsError


class UserRepository(ABC):
    @abstractmethod
    async def create(self, user: User) -> User:
        raise NotImplementedError

    @abstractmethod
    async def get_by_id(self, user_id: int) -> User | None:
        raise NotImplementedError

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None:
        raise NotImplementedError


class SqlAlchemyUserRepository(UserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, user: User) -> User:
        row = UserModel(
            email=user.email,
            password_hash=user.password_hash,
            created_at=datetime.now(),
        )
        self._session.add(row)
        try:
            await self._session.flush()
        except IntegrityError:
            raise EmailAlreadyExistsError("Пользователь с таким email уже зарегистрирован") from None  # noqa: RUF001
        return self._to_domain(row)

    async def get_by_id(self, user_id: int) -> User | None:
        row = await self._session.get(UserModel, user_id)
        return self._to_domain(row) if row is not None else None

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(select(UserModel).where(UserModel.email == email))
        row = result.scalar_one_or_none()
        return self._to_domain(row) if row is not None else None

    @staticmethod
    def _to_domain(row: UserModel) -> User:
        return User(
            id=row.id,
            email=row.email,
            password_hash=row.password_hash,
            telegram_user_id=row.telegram_user_id,
            telegram_active_project_id=row.telegram_active_project_id,
        )
