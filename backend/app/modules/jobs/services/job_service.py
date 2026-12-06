"""Long jobs: submit, list and stop. The jobs process (app.jobs_worker) runs them one at a time."""

from datetime import timedelta

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.core.errors import DomainError, NotFoundError
from app.core.observability import observed
from app.core.queue import MessageType, QueueSender, QueueSpec, QueueStatus, RetryPolicy
from app.modules.jobs.repositories.job_repository import JobRepository
from app.modules.jobs.repositories.models.tables import Job

# A job is tried 3 times, waiting 30 s and then 60 s: enough for a network hiccup; work already saved is not redone.
JOBS_QUEUE = QueueSpec(Job, RetryPolicy(max_attempts=3, first_delay=timedelta(seconds=30)))


class JobService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], clock: Clock) -> None:
        self._session_factory = session_factory
        self._clock = clock

    @observed(name="jobs.submit", level="info")
    async def submit[PayloadT: BaseModel](self, message_type: MessageType[PayloadT], payload: PayloadT) -> Job:
        """Queues a job; it starts as soon as the jobs before it are finished."""
        async with self._session_factory.begin() as session:
            return await self.submit_in(session, message_type, payload)

    @staticmethod
    async def submit_in[PayloadT: BaseModel](session: AsyncSession, message_type: MessageType[PayloadT], payload: PayloadT) -> Job:
        """Queues a job inside a transaction already open: it is saved only if the rest of the transaction is."""
        return await QueueSender(JOBS_QUEUE).send(session, message_type, payload)

    @observed(name="jobs.submit_limited", level="info")
    async def submit_limited[PayloadT: BaseModel](self, message_type: MessageType[PayloadT], payload: PayloadT, max_active: int) -> Job:
        """Queues a job unless `max_active` jobs of this type are already waiting or running, or the same one is.

        Raises:
            DomainError: The queue is full (code "job_queue_full") or the same job is already active (code "job_duplicate").
        """
        async with self._session_factory.begin() as session:
            jobs = JobRepository(session)
            await jobs.lock_message_type(message_type.name)  # two submits at the same moment cannot both pass the checks
            active = await jobs.active(message_type.name)
            if any(job.payload == payload.model_dump(mode="json") for job in active):
                raise DomainError("The same job is already waiting or running", code="job_duplicate")
            if len(active) >= max_active:
                raise DomainError("Too many jobs waiting: wait for the current one to finish", code="job_queue_full")
            return await QueueSender(JOBS_QUEUE).send(session, message_type, payload)

    async def active(self, message_type: MessageType[BaseModel]) -> list[Job]:
        """Jobs of this type waiting or running, oldest first."""
        async with self._session_factory() as session:
            return await JobRepository(session).active(message_type.name)

    async def latest(self, message_type: MessageType[BaseModel], limit: int) -> list[Job]:
        """The most recent jobs of this type, newest first."""
        async with self._session_factory() as session:
            return await JobRepository(session).latest(message_type.name, limit)

    @observed(name="jobs.request_stop", fields=["job_id"], level="info")
    async def request_stop(self, message_type: MessageType[BaseModel], job_id: int) -> Job:
        """Stops a job of this type: a waiting one at once, a running one at its next safe point.

        Raises:
            NotFoundError: No job of this type with this id.
            DomainError: The job is already finished (code "job_finished").
        """
        async with self._session_factory.begin() as session:
            job = await JobRepository(session).get_for_update(job_id)
            if job.message_type != message_type.name:
                raise NotFoundError("Job not found", details={"id": job_id})
            if job.is_finished:
                raise DomainError("The job is already finished", code="job_finished", details={"id": job_id})
            job.stop_requested = True
            if job.status is QueueStatus.PENDING:
                job.status = QueueStatus.STOPPED
                job.finished_at = self._clock.now()
        return job
