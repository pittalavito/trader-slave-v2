"""Queries of the `engine_events` table."""

from sqlalchemy import func, select

from app.db.repository import Repository
from app.engine.models.enums import EventType
from app.modules.engine_runs.repositories.models.query_results import ReasonCount
from app.modules.engine_runs.repositories.models.tables import EngineEvent


class EventRepository(Repository[EngineEvent]):
    model = EngineEvent

    async def of_run(self, run_id: int, limit: int) -> list[EngineEvent]:
        """The events of a run in time order (by id for events at the same time)."""
        query = select(EngineEvent).where(EngineEvent.run_id == run_id).order_by(EngineEvent.time, EngineEvent.id).limit(limit)
        return list(await self._session.scalars(query))

    async def reason_counts(self, run_id: int, event_type: EventType) -> list[ReasonCount]:
        """How many events of this type the run has for each reason, most frequent first."""
        count = func.count().label("count")
        query = (
            select(EngineEvent.reason, count)
            .where(EngineEvent.run_id == run_id, EngineEvent.event_type == event_type)
            .group_by(EngineEvent.reason)
            .order_by(count.desc(), EngineEvent.reason)
        )
        return [ReasonCount(reason, number) for reason, number in await self._session.execute(query)]
