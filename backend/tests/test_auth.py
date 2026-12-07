import asyncio
from datetime import timedelta

import pytest
from fastapi import APIRouter, FastAPI
from httpx import AsyncClient

from app.api.deps import ACCESS_COOKIE, require_role
from app.core.clock import SimulatedClock
from app.core.container import Container
from app.core.errors import AppError
from app.core.models.enums import RoleType
from app.modules.users.repositories.models.tables import User
from app.modules.users.services.user_service import UserService

PASSWORD = "password-lunga-di-prova"


async def _create(container: Container, email: str = "admin@example.com", role: RoleType = RoleType.ADMIN) -> User:
    return await UserService(container.session_factory, container.passwords).create(email, PASSWORD, role)


async def _login(client: AsyncClient, email: str = "admin@example.com", password: str = PASSWORD) -> int:
    response = await client.post("/auth/login", json={"email": email, "password": password})
    return response.status_code


async def test_login_sets_httponly_cookie_and_me_returns_the_user(container: Container, client: AsyncClient) -> None:
    user = await _create(container)
    response = await client.post("/auth/login", json={"email": " Admin@Example.com ", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json() == {"id": user.id, "email": "admin@example.com", "role": "admin"}
    assert ACCESS_COOKIE not in response.text  # the token is never in the body
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=strict" in cookie and "Max-Age=28800" in cookie

    me = await client.get("/auth/me")
    assert me.json() == {"id": user.id, "email": "admin@example.com", "role": "admin"}


async def test_wrong_password_unknown_email_and_disabled_user_get_the_same_error(container: Container, client: AsyncClient) -> None:
    user = await _create(container)
    assert await _login(client, password="sbagliata-sbagliata") == 401
    assert await _login(client, email="nessuno@example.com") == 401
    async with container.session_factory.begin() as session:
        (await session.get(User, user.id)).is_active = False  # type: ignore[union-attr]
    response = await client.post("/auth/login", json={"email": "admin@example.com", "password": PASSWORD})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "wrong_credentials"


async def test_me_needs_a_valid_unexpired_cookie(container: Container, client: AsyncClient, clock: SimulatedClock) -> None:
    assert (await client.get("/auth/me")).json()["error"]["code"] == "not_authenticated"
    await _create(container)
    await _login(client)
    clock.advance(timedelta(hours=8, seconds=1))
    response = await client.get("/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "token_expired"


async def test_logout_removes_the_cookie(container: Container, client: AsyncClient) -> None:
    await _create(container)
    await _login(client)
    assert (await client.post("/auth/logout")).status_code == 204
    assert (await client.get("/auth/me")).status_code == 401


async def test_require_role_lets_through_only_the_given_roles(app: FastAPI, container: Container, client: AsyncClient) -> None:
    router = APIRouter()

    @router.get("/admin-only", dependencies=[require_role(RoleType.ADMIN)])
    async def admin_only() -> dict[str, bool]:
        return {"ok": True}

    app.include_router(router)
    await _create(container, "osservatore@example.com", RoleType.OBSERVER)
    await _login(client, "osservatore@example.com")
    response = await client.get("/admin-only")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "role_not_allowed"

    await _create(container, "admin@example.com", RoleType.ADMIN)
    await _login(client, "admin@example.com")
    assert (await client.get("/admin-only")).json() == {"ok": True}


@pytest.mark.parametrize(
    ("email", "password", "code"),
    [
        ("senza-chiocciola", PASSWORD, "invalid_email"),
        ("a@example.com", "corta", "password_too_short"),
        ("a@example.com", "x" * 257, "password_too_long"),
    ],
)
async def test_create_user_checks_email_and_password(container: Container, email: str, password: str, code: str) -> None:
    with pytest.raises(AppError) as error:
        await UserService(container.session_factory, container.passwords).create(email, password, RoleType.USER)
    assert error.value.code == code


async def test_create_user_refuses_duplicate_email(container: Container) -> None:
    await _create(container, "a@example.com")
    with pytest.raises(AppError) as error:
        await _create(container, " A@example.com")
    assert error.value.code == "email_taken"


async def test_two_creations_with_the_same_email_give_one_user(container: Container) -> None:
    results = await asyncio.gather(_create(container, "a@example.com"), _create(container, "a@example.com"), return_exceptions=True)

    assert sum(isinstance(r, User) for r in results) == 1
    [error] = [r for r in results if isinstance(r, AppError)]
    assert error.code == "email_taken"


async def test_login_refuses_a_huge_password_before_hashing_it(container: Container, client: AsyncClient) -> None:
    await _create(container)
    assert await _login(client, password="x" * 10_000) == 422
