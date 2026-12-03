"""Queries of the `jobs` table."""

from sqlalchemy import func, select

from app.core.errors import NotFoundError
from app.core.queue import QueueStatus
from app.db.repository import Repository
from app.modules.jobs.repositories.models.tables import Job


class JobRepository(Repository[Job]):
    model = Job

    async def latest(self, kind: str, limit: int) -> list[Job]:
        """The most recent jobs of this kind, newest first."""
        rows = await self._session.scalars(select(Job).where(Job.kind == kind).order_by(Job.id.desc()).limit(limit))
        return list(rows)

    async def active(self, kind: str) -> list[Job]:
        """Jobs of this kind waiting or running, oldest first."""
        statuses = (QueueStatus.PENDING, QueueStatus.RUNNING)
        rows = await self._session.scalars(select(Job).where(Job.kind == kind, Job.status.in_(statuses)).order_by(Job.id))
        return list(rows)

    async def lock_kind(self, kind: str) -> None:
        """Serializes the submits of this kind until the end of the transaction (Postgres advisory lock)."""
        await self._session.execute(select(func.pg_advisory_xact_lock(func.hashtext(kind))))

    async def get_for_update(self, job_id: int) -> Job:
        """The job, locked until the end of the transaction (the listener cannot take it meanwhile).

        Raises:
            NotFoundError: No such job.
        """
        job = await self._session.scalar(select(Job).where(Job.id == job_id).with_for_update())
        if job is None:
            raise NotFoundError("Job not found", details={"id": job_id})
        return job
