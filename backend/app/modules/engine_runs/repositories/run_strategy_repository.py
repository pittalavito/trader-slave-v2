"""Queries of the `engine_run_strategies` table."""

from app.db.repository import Repository
from app.modules.engine_runs.repositories.models.tables import EngineRunStrategy


class RunStrategyRepository(Repository[EngineRunStrategy]):
    model = EngineRunStrategy

    async def of_run(self, run_id: int) -> list[EngineRunStrategy]:
        """The strategies of a run, in the order they were added."""
        return await self.find_all(run_id=run_id, order_by=EngineRunStrategy.id)
