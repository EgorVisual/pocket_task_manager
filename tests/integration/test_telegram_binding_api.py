from httpx import AsyncClient

from services.telegram_binding_service import CODE_LENGTH, CODE_TTL_MINUTES


async def test_telegram_endpoints_require_auth(client: AsyncClient) -> None:
    assert (await client.post("/api/v1/auth/telegram-code")).status_code == 401
    assert (await client.delete("/api/v1/auth/telegram")).status_code == 401


async def test_generate_telegram_code(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.post("/api/v1/auth/telegram-code", headers=auth_headers)

    assert response.status_code == 201
    body = response.json()
    assert len(body["code"]) == CODE_LENGTH
    assert body["expires_in_seconds"] == CODE_TTL_MINUTES * 60


async def test_unbind_telegram(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.delete("/api/v1/auth/telegram", headers=auth_headers)

    assert response.status_code == 204


async def test_generate_telegram_code_rate_limited(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    for _ in range(5):
        response = await client.post("/api/v1/auth/telegram-code", headers=auth_headers)
        assert response.status_code == 201

    response = await client.post("/api/v1/auth/telegram-code", headers=auth_headers)

    assert response.status_code == 429
