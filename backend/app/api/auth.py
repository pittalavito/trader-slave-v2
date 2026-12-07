"""Login and logout. The access token travels in an httpOnly cookie, never in the response body."""

from fastapi import APIRouter, Response

from app.api.deps import ACCESS_COOKIE, ContainerDep, CurrentUser, UserServiceDep
from app.core.models.id_models import UserId
from app.modules.users.controllers.models.requests import LoginRequest
from app.modules.users.controllers.models.responses import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(body: LoginRequest, response: Response, container: ContainerDep, users: UserServiceDep) -> UserResponse:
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
    return UserResponse.model_validate(user)


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/", httponly=True, samesite="strict")


@router.get("/me")
async def me(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user)
