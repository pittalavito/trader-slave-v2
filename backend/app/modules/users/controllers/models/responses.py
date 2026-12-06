"""What the users API returns."""

from pydantic import BaseModel, ConfigDict

from app.core.enums import RoleType


class UserResponse(BaseModel):
    """A user as the frontend sees it: never the password hash."""

    model_config = ConfigDict(strict=True, from_attributes=True)

    id: int
    email: str
    role: RoleType
