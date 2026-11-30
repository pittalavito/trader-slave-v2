"""Login and logout. The access token travels in an httpOnly cookie, never in the response body."""

from fastapi import APIRouter, Response

from app.api.deps import ACCESS_COOKIE, ContainerDep, CurrentUser, UsersDep
from app.core.types import UserId
from app.modules.users.schemas import LoginRequest, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(body: LoginRequest, response: Response, container: ContainerDep, users: UsersDep) -> UserOut:
    user = await users.authenticate(body.email, body.password)
    settings = container.settings
    response.set_cookie(
        ACCESS_COOKIE,
        container.tokens.create(UserId(user.id), user.role),
        max_age=settings.jwt_expire_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",  # not sent by requests coming from other sites (basic CSRF protection)
        path="/",
    )
    return UserOut.model_validate(user)


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/", httponly=True, samesite="strict")


@router.get("/me")
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
