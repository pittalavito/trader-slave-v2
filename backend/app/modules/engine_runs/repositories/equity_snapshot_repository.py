"""Queries of the `engine_equity_snapshots` table."""

from sqlalchemy import select

from app.db.repository import Repository
from app.modules.engine_runs.repositories.models.tables import EngineEquitySnapshot


class EquitySnapshotRepository(Repository[EngineEquitySnapshot]):
    model = EngineEquitySnapshot

    async def series(self, run_id: int, run_strategy_id: int | None) -> list[EngineEquitySnapshot]:
        """The equity line of one strategy, or of the whole run when `run_strategy_id` is None, in time order."""
        strategy_filter = (
            EngineEquitySnapshot.run_strategy_id.is_(None)
            if run_strategy_id is None
            else EngineEquitySnapshot.run_strategy_id == run_strategy_id
        )
        query = (
            select(EngineEquitySnapshot).where(EngineEquitySnapshot.run_id == run_id, strategy_filter).order_by(EngineEquitySnapshot.time)
        )
        return list(await self._session.scalars(query))

    async def last_total(self, run_id: int) -> EngineEquitySnapshot | None:
        """The latest equity of the whole run (None before anything is saved)."""
        query = (
            select(EngineEquitySnapshot)
            .where(EngineEquitySnapshot.run_id == run_id, EngineEquitySnapshot.run_strategy_id.is_(None))
            .order_by(EngineEquitySnapshot.time.desc())
            .limit(1)
        )
        return (await self._session.scalars(query)).first()
