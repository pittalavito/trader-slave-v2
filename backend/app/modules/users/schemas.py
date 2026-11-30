"""Data of the users area that enters or leaves the API."""

from pydantic import BaseModel, ConfigDict, Field

from app.core.security import Role

MIN_PASSWORD_LENGTH = 12
# Upper limit: argon2 on a huge password would keep the CPU busy (an easy way to slow the server down).
MAX_PASSWORD_LENGTH = 256
MAX_EMAIL_LENGTH = 320  # longest email address allowed by the standard


class LoginRequest(BaseModel):
    model_config = ConfigDict(strict=True)

    email: str = Field(min_length=3, max_length=MAX_EMAIL_LENGTH)
    password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)


class UserOut(BaseModel):
    """A user as the frontend sees it: never the password hash."""

    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    email: str
    role: Role
