from sqlalchemy import Boolean, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models.enums import RoleType
from app.db.base import Base, TimestampMixin


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[RoleType] = mapped_column(Enum(RoleType, name="role_type", values_callable=lambda roles: [role.value for role in roles]))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
