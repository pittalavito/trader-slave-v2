"""Queries of the `engine_run_strategy_markets` table."""

from sqlalchemy import select

from app.db.repository import Repository
from app.modules.engine_runs.repositories.models.tables import EngineRunStrategyMarket


class RunStrategyMarketRepository(Repository[EngineRunStrategyMarket]):
    model = EngineRunStrategyMarket

    async def market_ids(self, run_strategy_id: int) -> list[int]:
        """The markets a strategy trades in its run."""
        query = (
            select(EngineRunStrategyMarket.market_id)
            .where(EngineRunStrategyMarket.run_strategy_id == run_strategy_id)
            .order_by(EngineRunStrategyMarket.market_id)
        )
        return list(await self._session.scalars(query))

    def add_markets(self, run_strategy_id: int, market_ids: list[int]) -> None:
        self.add_all([EngineRunStrategyMarket(run_strategy_id=run_strategy_id, market_id=market_id) for market_id in market_ids])
