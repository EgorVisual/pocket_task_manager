from abc import ABC, abstractmethod
from datetime import datetime

from sqlalchemy import func, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import (
    User as UserModel,
    TelegramBindCode as TelegramBindCodeModel,
)
from domain.user import User
from domain.telegram import TelegramBindCode
from services.exceptions import TelegramBindConflictError


class TelegramBindingRepository(ABC):
    @abstractmethod
    async def add_code(self, user_id: int, code_hash: str, expires_at: datetime) -> None:
        raise NotImplementedError

    @abstractmethod
    async def list_valid_codes(self, now: datetime) -> list[TelegramBindCode]:
        raise NotImplementedError

    @abstractmethod
    async def delete_user_codes(self, user_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    async def count_codes_since(self, user_id: int, since: datetime) -> int:
        raise NotImplementedError

    @abstractmethod
    async def bind(self, user_id: int, telegram_user_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    async def unbind(self, user_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    async def get_user_by_telegram_id(self, telegram_user_id: int) -> User | None:
        raise NotImplementedError

    @abstractmethod
    async def set_active_project(self, user_id: int, project_id: int) -> None:
        raise NotImplementedError


class SqlAlchemyTelegramBindingRepository(TelegramBindingRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_code(self, user_id: int, code_hash: str, expires_at: datetime) -> None:
        row = TelegramBindCodeModel(
            user_id=user_id,
            code_hash=code_hash,
            created_at=datetime.now(),
            expires_at=expires_at,
        )
        self._session.add(row)
        await self._session.flush()

    async def list_valid_codes(self, now: datetime) -> list[TelegramBindCode]:
        result = await self._session.execute(
            select(TelegramBindCodeModel).where(TelegramBindCodeModel.expires_at > now)
        )
        return [self._to_domain(row) for row in result.scalars().all()]

    async def delete_user_codes(self, user_id: int) -> None:
        await self._session.execute(delete(TelegramBindCodeModel).where(TelegramBindCodeModel.user_id == user_id))
        await self._session.flush()

    async def count_codes_since(self, user_id: int, since: datetime) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(TelegramBindCodeModel)
            .where(
                TelegramBindCodeModel.user_id == user_id,
                TelegramBindCodeModel.created_at >= since,
            )
        )
        return int(result.scalar_one())

    async def bind(self, user_id: int, telegram_user_id: int) -> None:
        row = await self._session.get(UserModel, user_id)
        if row is None:
            return
        row.telegram_user_id = telegram_user_id
        try:
            await self._session.flush()
        except IntegrityError:
            await self._session.rollback()
            raise TelegramBindConflictError("Telegram-аккаунт уже привязан к другому пользователю") from None

    async def unbind(self, user_id: int) -> None:
        row = await self._session.get(UserModel, user_id)
        if row is None:
            return
        row.telegram_user_id = None
        await self._session.flush()

    async def get_user_by_telegram_id(self, telegram_user_id: int) -> User | None:
        result = await self._session.execute(select(UserModel).where(UserModel.telegram_user_id == telegram_user_id))
        row = result.scalar_one_or_none()
        return self._to_user(row) if row is not None else None

    async def set_active_project(self, user_id: int, project_id: int) -> None:
        row = await self._session.get(UserModel, user_id)
        if row is None:
            return
        row.telegram_active_project_id = project_id
        await self._session.flush()

    @staticmethod
    def _to_domain(row: TelegramBindCodeModel) -> TelegramBindCode:
        return TelegramBindCode(
            id=row.id,
            user_id=row.user_id,
            code_hash=row.code_hash,
            created_at=row.created_at,
            expires_at=row.expires_at,
        )

    @staticmethod
    def _to_user(row: UserModel) -> User:
        return User(
            id=row.id,
            email=row.email,
            password_hash=row.password_hash,
            telegram_user_id=row.telegram_user_id,
            telegram_active_project_id=row.telegram_active_project_id,
        )
