"""Queries of the `users` table."""

from app.db.repository import Repository
from app.modules.users.repositories.models.tables import User


class UserRepository(Repository[User]):
    model = User

    async def find_by_email(self, email: str) -> User | None:
        """The user with this email (already normalized), or None."""
        return await self.find_one(email=email)

    async def is_email_taken(self, email: str) -> bool:
        return await self.count(email=email) > 0
