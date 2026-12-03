"""Queries of the `engine_events` table."""

from sqlalchemy import select

from app.db.repository import Repository
from app.modules.engine_runs.repositories.models.tables import EngineEvent


class EventRepository(Repository[EngineEvent]):
    model = EngineEvent

    async def of_run(self, run_id: int, limit: int) -> list[EngineEvent]:
        """The events of a run in time order (by id for events at the same time)."""
        query = select(EngineEvent).where(EngineEvent.run_id == run_id).order_by(EngineEvent.time, EngineEvent.id).limit(limit)
        return list(await self._session.scalars(query))
