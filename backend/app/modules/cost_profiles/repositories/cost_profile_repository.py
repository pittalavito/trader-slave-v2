"""Queries of the `cost_profiles` table."""

from app.db.repository import Repository
from app.modules.cost_profiles.repositories.models.tables import CostProfile


class CostProfileRepository(Repository[CostProfile]):
    model = CostProfile

    async def all_by_name(self) -> list[CostProfile]:
        return await self.find_all(order_by=CostProfile.name)

    async def find_by_name(self, name: str) -> CostProfile | None:
        return await self.find_one(name=name)

    async def delete(self, profile: CostProfile) -> None:
        await self._session.delete(profile)
