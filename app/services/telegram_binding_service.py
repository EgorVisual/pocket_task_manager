import secrets
from datetime import datetime, timedelta

from pwdlib import PasswordHash

from domain.user import User
from domain.telegram import TelegramBindCode
from services.exceptions import (
    TelegramBindConflictError,
    TelegramBindRateLimitError,
    InvalidTelegramBindCodeError,
)
from repositories.telegram_binding_repository import TelegramBindingRepository


CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
CODE_LENGTH = 8
CODE_TTL_MINUTES = 10
MAX_CODES_PER_HOUR = 5


class TelegramBindingService:
    def __init__(self, repository: TelegramBindingRepository) -> None:
        self._repository = repository
        self._password_hash = PasswordHash.recommended()

    async def generate_code(self, user_id: int) -> str:
        now = datetime.now()
        count = await self._repository.count_codes_since(user_id, now - timedelta(seconds=1))
        if count >= MAX_CODES_PER_HOUR:
            raise TelegramBindRateLimitError("Слишком много запросов кода, попробуйте позже")
        code = self._generate_code()
        expires_at = now + timedelta(minutes=CODE_TTL_MINUTES)
        await self._repository.add_code(user_id, self._password_hash.hash(code), expires_at)
        return code

    async def bind(self, telegram_user_id: int, code: str) -> None:
        codes = await self._repository.list_valid_codes(datetime.now())
        latest_by_user: dict[int, TelegramBindCode] = {}
        for bind_code in codes:
            current = latest_by_user.get(bind_code.user_id)
            if current is None or bind_code.id > current.id:
                latest_by_user[bind_code.user_id] = bind_code

        for target_user_id, bind_code in latest_by_user.items():
            if not self._password_hash.verify(code, bind_code.code_hash):
                continue
            existing = await self._repository.get_user_by_telegram_id(telegram_user_id)
            if existing is not None and existing.id != target_user_id:
                raise TelegramBindConflictError("Telegram-аккаунт уже привязан к другому пользователю")
            await self._repository.delete_user_codes(target_user_id)
            await self._repository.bind(target_user_id, telegram_user_id)
            return

        raise InvalidTelegramBindCodeError("Неверный или просроченный код")

    async def unbind(self, user_id: int) -> None:
        await self._repository.unbind(user_id)

    async def get_user_by_telegram_id(self, telegram_user_id: int) -> User | None:
        return await self._repository.get_user_by_telegram_id(telegram_user_id)

    async def set_active_project(self, user_id: int, project_id: int) -> None:
        await self._repository.set_active_project(user_id, project_id)

    @staticmethod
    def _generate_code() -> str:
        return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
