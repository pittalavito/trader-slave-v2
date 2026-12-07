"""Queries of the `engine_positions` table."""

from app.db.repository import Repository
from app.engine.models.enums import PositionStatus
from app.modules.engine_runs.repositories.models.tables import EnginePosition


class PositionRepository(Repository[EnginePosition]):
    model = EnginePosition

    async def open_positions(self, run_id: int) -> list[EnginePosition]:
        """Open positions of the run, oldest first."""
        return await self.find_all(run_id=run_id, status=PositionStatus.OPEN, order_by=EnginePosition.id)

    async def of_run(self, run_id: int) -> list[EnginePosition]:
        """Every position of the run, in the order they opened."""
        return await self.find_all(run_id=run_id, order_by=EnginePosition.id)
