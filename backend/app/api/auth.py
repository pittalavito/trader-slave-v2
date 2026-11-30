"""Login and logout. The access token travels in an httpOnly cookie, never in the response body."""

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field

from app.api.deps import ACCESS_COOKIE, ContainerDep, CurrentUser, UsersDep
from app.core.security import Role
from app.core.types import UserId
from app.modules.users.models import User
from app.modules.users.service import MAX_PASSWORD_LENGTH

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    model_config = ConfigDict(strict=True)

    # Upper limits: argon2 on a huge password would keep the CPU busy (an easy way to slow the server down).
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)


class UserOut(BaseModel):
    id: int
    email: str
    role: Role

    @classmethod
    def of(cls, user: User) -> "UserOut":
        return cls(id=user.id, email=user.email, role=user.role)


@router.post("/login")
async def login(body: LoginRequest, response: Response, container: ContainerDep, users: UsersDep) -> UserOut:
    user = await users.authenticate(body.email, body.password)
    settings = container.settings
    response.set_cookie(
        ACCESS_COOKIE,
        container.tokens.create(UserId(user.id), user.role),
        max_age=settings.jwt_expire_minutes * 60,
        httponly=True,
        secure=settings.is_production,  # HTTPS only on the server; plain http works in local development
        samesite="strict",  # not sent by requests coming from other sites (basic CSRF protection)
        path="/",
    )
    return UserOut.of(user)


@router.post("/logout", status_code=204)
async def logout(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/", httponly=True, samesite="strict")


@router.get("/me")
async def me(user: CurrentUser) -> UserOut:
    return UserOut.of(user)
