from datetime import datetime, timedelta

from pwdlib import PasswordHash
import pytest

from domain.user import User
from domain.telegram import TelegramBindCode
from services.exceptions import (
    TelegramBindConflictError,
    TelegramBindRateLimitError,
    InvalidTelegramBindCodeError,
)
from services.telegram_binding_service import CODE_LENGTH, CODE_ALPHABET, TelegramBindingService
from repositories.telegram_binding_repository import TelegramBindingRepository


USER_ID = 1


class FakeTelegramBindingRepository(TelegramBindingRepository):
    def __init__(self) -> None:
        self._codes: dict[int, TelegramBindCode] = {}
        self._next_id = 1
        self._bindings: dict[int, int] = {}
        self._active_projects: dict[int, int] = {}

    async def add_code(self, user_id: int, code_hash: str, expires_at: datetime) -> None:
        self._codes[self._next_id] = TelegramBindCode(
            id=self._next_id,
            user_id=user_id,
            code_hash=code_hash,
            created_at=datetime.now(),
            expires_at=expires_at,
        )
        self._next_id += 1

    async def list_valid_codes(self, now: datetime) -> list[TelegramBindCode]:
        return [code for code in self._codes.values() if code.expires_at > now]

    async def delete_user_codes(self, user_id: int) -> None:
        self._codes = {code_id: code for code_id, code in self._codes.items() if code.user_id != user_id}

    async def count_codes_since(self, user_id: int, since: datetime) -> int:
        return sum(1 for code in self._codes.values() if code.user_id == user_id and code.created_at >= since)

    async def bind(self, user_id: int, telegram_user_id: int) -> None:
        self._bindings[user_id] = telegram_user_id

    async def unbind(self, user_id: int) -> None:
        self._bindings.pop(user_id, None)

    async def get_user_by_telegram_id(self, telegram_user_id: int) -> User | None:
        for user_id, bound_telegram_id in self._bindings.items():
            if bound_telegram_id == telegram_user_id:
                return User(
                    id=user_id,
                    email=f"user{user_id}@example.com",
                    password_hash="x",  # noqa: S106
                    telegram_user_id=telegram_user_id,
                )
        return None

    async def set_active_project(self, user_id: int, project_id: int) -> None:
        self._active_projects[user_id] = project_id


@pytest.fixture
def repository() -> FakeTelegramBindingRepository:
    return FakeTelegramBindingRepository()


@pytest.fixture
def service(repository: FakeTelegramBindingRepository) -> TelegramBindingService:
    return TelegramBindingService(repository)


async def test_generate_code_format(service: TelegramBindingService) -> None:
    code = await service.generate_code(USER_ID)

    assert len(code) == CODE_LENGTH
    assert all(char in CODE_ALPHABET for char in code)


async def test_generate_code_stores_hash(
    service: TelegramBindingService, repository: FakeTelegramBindingRepository
) -> None:
    code = await service.generate_code(USER_ID)

    valid = await repository.list_valid_codes(datetime.now())
    assert len(valid) == 1
    assert valid[0].code_hash != code
    assert PasswordHash.recommended().verify(code, valid[0].code_hash)


async def test_generate_code_rate_limited(service: TelegramBindingService) -> None:
    for _ in range(5):
        await service.generate_code(USER_ID)

    with pytest.raises(TelegramBindRateLimitError):
        await service.generate_code(USER_ID)


async def test_bind_with_valid_code(service: TelegramBindingService) -> None:
    code = await service.generate_code(USER_ID)

    await service.bind(123, code)

    user = await service.get_user_by_telegram_id(123)
    assert user is not None
    assert user.id == USER_ID


async def test_bind_with_invalid_code(service: TelegramBindingService) -> None:
    await service.generate_code(USER_ID)

    with pytest.raises(InvalidTelegramBindCodeError):
        await service.bind(123, "WRONG000")


async def test_bind_with_expired_code(
    service: TelegramBindingService, repository: FakeTelegramBindingRepository
) -> None:
    password_hash = PasswordHash.recommended()
    await repository.add_code(USER_ID, password_hash.hash("EXPIRED0"), datetime.now() - timedelta(minutes=1))

    with pytest.raises(InvalidTelegramBindCodeError):
        await service.bind(123, "EXPIRED0")


async def test_bind_code_is_single_use(service: TelegramBindingService) -> None:
    code = await service.generate_code(USER_ID)

    await service.bind(123, code)

    with pytest.raises(InvalidTelegramBindCodeError):
        await service.bind(456, code)


async def test_bind_new_code_invalidates_previous(service: TelegramBindingService) -> None:
    old_code = await service.generate_code(USER_ID)
    new_code = await service.generate_code(USER_ID)

    with pytest.raises(InvalidTelegramBindCodeError):
        await service.bind(123, old_code)

    await service.bind(123, new_code)
    assert (await service.get_user_by_telegram_id(123)).id == USER_ID  # type: ignore[union-attr]


async def test_bind_replaces_previous_binding(service: TelegramBindingService) -> None:
    first_code = await service.generate_code(USER_ID)
    await service.bind(111, first_code)

    second_code = await service.generate_code(USER_ID)
    await service.bind(222, second_code)

    assert await service.get_user_by_telegram_id(111) is None
    user = await service.get_user_by_telegram_id(222)
    assert user is not None
    assert user.id == USER_ID


async def test_bind_rejects_telegram_bound_to_other_user(service: TelegramBindingService) -> None:
    other_code = await service.generate_code(2)
    await service.bind(123, other_code)

    code = await service.generate_code(USER_ID)

    with pytest.raises(TelegramBindConflictError):
        await service.bind(123, code)

    assert (await service.get_user_by_telegram_id(123)).id == 2  # type: ignore[union-attr]


async def test_unbind_breaks_link(service: TelegramBindingService) -> None:
    code = await service.generate_code(USER_ID)
    await service.bind(123, code)

    await service.unbind(USER_ID)

    assert await service.get_user_by_telegram_id(123) is None
