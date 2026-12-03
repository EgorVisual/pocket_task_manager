import jwt
from pwdlib import PasswordHash
import pytest

from domain.user import User
from services.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from services.auth_service import AuthService
from repositories.user_repository import UserRepository


JWT_SECRET = "unit-test-secret"


class FakeUserRepository(UserRepository):
    def __init__(self) -> None:
        self._users: dict[int, User] = {}
        self._by_email: dict[str, User] = {}
        self._next_id = 1

    async def create(self, user: User) -> User:
        user.id = self._next_id
        self._next_id += 1
        self._users[user.id] = user
        self._by_email[user.email] = user
        return user

    async def get_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    async def get_by_email(self, email: str) -> User | None:
        return self._by_email.get(email)


@pytest.fixture
def auth_service() -> AuthService:
    return AuthService(FakeUserRepository(), jwt_secret=JWT_SECRET)


async def test_register_hashes_password(auth_service: AuthService) -> None:
    user = await auth_service.register("user@example.com", "password123")

    assert user.password_hash != "password123"
    assert PasswordHash.recommended().verify("password123", user.password_hash)


async def test_register_duplicate_email_raises(auth_service: AuthService) -> None:
    await auth_service.register("user@example.com", "password123")

    with pytest.raises(EmailAlreadyExistsError):
        await auth_service.register("user@example.com", "another-password")


async def test_login_returns_valid_token(auth_service: AuthService) -> None:
    await auth_service.register("user@example.com", "password123")

    token = await auth_service.login("user@example.com", "password123")

    payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    assert payload["sub"] == "1"


async def test_login_with_wrong_password_raises(auth_service: AuthService) -> None:
    await auth_service.register("user@example.com", "password123")

    with pytest.raises(InvalidCredentialsError):
        await auth_service.login("user@example.com", "wrong-password")


async def test_login_with_unknown_email_raises(auth_service: AuthService) -> None:
    with pytest.raises(InvalidCredentialsError):
        await auth_service.login("unknown@example.com", "password123")


async def test_authenticate_valid_token_returns_user(auth_service: AuthService) -> None:
    await auth_service.register("user@example.com", "password123")
    token = await auth_service.login("user@example.com", "password123")

    user = await auth_service.authenticate(token)

    assert user.email == "user@example.com"


async def test_authenticate_invalid_token_raises(auth_service: AuthService) -> None:
    with pytest.raises(InvalidCredentialsError):
        await auth_service.authenticate("not-a-valid-token")
