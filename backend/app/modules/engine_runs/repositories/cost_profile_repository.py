"""Queries of the `cost_profiles` table."""

from app.db.repository import Repository
from app.modules.engine_runs.repositories.models.tables import CostProfile


class CostProfileRepository(Repository[CostProfile]):
    model = CostProfile

    async def all_by_name(self) -> list[CostProfile]:
        return await self.find_all(order_by=CostProfile.name)
