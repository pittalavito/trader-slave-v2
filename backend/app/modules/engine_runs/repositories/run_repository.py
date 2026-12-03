"""Queries of the `engine_runs` table."""

from sqlalchemy import delete, select

from app.db.repository import Repository
from app.modules.engine_runs.repositories.models.tables import EngineRun, RunKind


class RunRepository(Repository[EngineRun]):
    model = EngineRun

    async def latest(self, kind: RunKind, limit: int) -> list[EngineRun]:
        """The most recent runs of this kind, newest first."""
        rows = await self._session.scalars(select(EngineRun).where(EngineRun.kind == kind).order_by(EngineRun.id.desc()).limit(limit))
        return list(rows)

    async def delete(self, run_id: int) -> None:
        """Deletes the run; its strategies, orders, positions, events and snapshots go with it (ON DELETE CASCADE)."""
        await self._session.execute(delete(EngineRun).where(EngineRun.id == run_id))
