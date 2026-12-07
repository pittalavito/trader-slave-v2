"""Data of the login tokens."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.models.enums import RoleType
from app.core.types import UserId


class TokenPayload(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)

    user_id: UserId
    role: RoleType
    expires_at: datetime
