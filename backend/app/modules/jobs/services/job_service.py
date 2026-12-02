"""Long jobs: submit, list and stop. The jobs process (app.jobs_worker) runs them one at a time."""

from datetime import timedelta

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.core.errors import DomainError, NotFoundError
from app.core.observability import observed
from app.core.queue import MessageKind, QueueSender, QueueSpec, QueueStatus, RetryPolicy
from app.modules.jobs.repositories.job_repository import JobRepository
from app.modules.jobs.repositories.models.tables import Job

# A job is tried 3 times, waiting 30 s and then 60 s: enough for a network hiccup; work already saved is not redone.
JOBS_QUEUE = QueueSpec(Job, RetryPolicy(max_attempts=3, first_delay=timedelta(seconds=30)))


class JobService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], clock: Clock) -> None:
        self._session_factory = session_factory
        self._clock = clock

    @observed(name="jobs.submit", level="info")
    async def submit[PayloadT: BaseModel](self, kind: MessageKind[PayloadT], payload: PayloadT) -> Job:
        """Queues a job; it starts as soon as the jobs before it are finished."""
        async with self._session_factory.begin() as session:
            return await QueueSender(JOBS_QUEUE).send(session, kind, payload)

    @observed(name="jobs.submit_limited", level="info")
    async def submit_limited[PayloadT: BaseModel](self, kind: MessageKind[PayloadT], payload: PayloadT, max_active: int) -> Job:
        """Queues a job unless `max_active` jobs of this kind are already waiting or running, or the same one is.

        Raises:
            DomainError: The queue is full (code "job_queue_full") or the same job is already active (code "job_duplicate").
        """
        async with self._session_factory.begin() as session:
            jobs = JobRepository(session)
            await jobs.lock_kind(kind.name)  # two submits at the same moment cannot both pass the checks
            active = await jobs.active(kind.name)
            if any(job.payload == payload.model_dump(mode="json") for job in active):
                raise DomainError("The same job is already waiting or running", code="job_duplicate")
            if len(active) >= max_active:
                raise DomainError("Too many jobs waiting: wait for the current one to finish", code="job_queue_full")
            return await QueueSender(JOBS_QUEUE).send(session, kind, payload)

    async def active(self, kind: MessageKind[BaseModel]) -> list[Job]:
        """Jobs of this kind waiting or running, oldest first."""
        async with self._session_factory() as session:
            return await JobRepository(session).active(kind.name)

    async def latest(self, kind: MessageKind[BaseModel], limit: int) -> list[Job]:
        """The most recent jobs of this kind, newest first."""
        async with self._session_factory() as session:
            return await JobRepository(session).latest(kind.name, limit)

    @observed(name="jobs.request_stop", fields=["job_id"], level="info")
    async def request_stop(self, kind: MessageKind[BaseModel], job_id: int) -> Job:
        """Stops a job of this kind: a waiting one at once, a running one at its next safe point.

        Raises:
            NotFoundError: No job of this kind with this id.
            DomainError: The job is already finished (code "job_finished").
        """
        async with self._session_factory.begin() as session:
            job = await JobRepository(session).get_for_update(job_id)
            if job.kind != kind.name:
                raise NotFoundError("Job not found", details={"id": job_id})
            if job.is_finished:
                raise DomainError("The job is already finished", code="job_finished", details={"id": job_id})
            job.stop_requested = True
            if job.status is QueueStatus.PENDING:
                job.status = QueueStatus.STOPPED
                job.finished_at = self._clock.now()
        return job
