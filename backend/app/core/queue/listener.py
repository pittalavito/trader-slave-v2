"""Listening side of a queue: waits for NOTIFY and runs the pending messages one at a time, in order.

A message is taken in a short transaction (status "running"), run outside any transaction (a long job
writes its own data and progress meanwhile) and closed in another short transaction: done, stopped,
pending again for a later attempt, or failed after the last one. Run one listener per queue: at start
it puts back to "pending" the messages a crash left "running".
"""

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import psycopg
from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.core.observability import add_result, correlation_scope, get_logger, observed
from app.core.queue.context import MessageContext, StopRequested
from app.core.queue.kinds import KindHandler
from app.core.queue.queue_table import MAX_ERROR_LENGTH, QueueMessage, QueueStatus, Stoppable
from app.core.queue.spec import QueueSpec

# Without notifications the listener still looks at the table this often, for messages waiting for a retry.
IDLE_CHECK_SECONDS = 5.0
log = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class ListenerSetup:
    """What every listener needs from the process that runs it."""

    session_factory: async_sessionmaker[AsyncSession]
    database_url: str
    clock: Clock


@dataclass(frozen=True, slots=True)
class ClaimedMessage:
    id: int
    kind: str
    payload: dict[str, Any]
    attempt: int


class Outcome(StrEnum):
    DONE = "done"
    STOPPED = "stopped"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class RunResult:
    outcome: Outcome
    error: str | None = None


class QueueListener[RowT: QueueMessage]:
    def __init__(self, setup: ListenerSetup, spec: QueueSpec[RowT], handlers: Sequence[KindHandler[Any]]) -> None:
        self._setup = setup
        self._spec = spec
        self._handlers = {handler.kind.name: handler for handler in handlers}
        # psycopg wants the URL without the SQLAlchemy driver prefix.
        self._dsn = setup.database_url.replace("postgresql+psycopg://", "postgresql://", 1)

    async def run(self, stop: asyncio.Event) -> None:
        """Listens until `stop` is set; first resumes what a previous run left behind."""
        channel = self._spec.channel
        async with await psycopg.AsyncConnection.connect(self._dsn, autocommit=True) as conn:
            await conn.execute(f"LISTEN {channel}")
            log.info("queue.listening", channel=channel)
            await self.requeue_interrupted()
            await self.process_pending()
            while not stop.is_set():
                async for _ in conn.notifies(timeout=IDLE_CHECK_SECONDS, stop_after=1):
                    pass
                await self.process_pending()

    async def requeue_interrupted(self) -> int:
        """Puts back to "pending" the messages left "running" by a crash or a restart. Returns how many."""
        table = self._spec.table
        async with self._setup.session_factory.begin() as session:
            result = await session.execute(
                update(table).where(table.status == QueueStatus.RUNNING).values(status=QueueStatus.PENDING).returning(table.id)
            )
            count = len(result.all())
        if count:
            log.warning("queue.requeued_interrupted", channel=self._spec.channel, count=count)
        return count

    async def process_pending(self) -> int:
        """Runs the pending messages whose time has come, one at a time. Returns how many were run."""
        processed = 0
        while (claimed := await self._claim()) is not None:
            with correlation_scope(f"{self._spec.channel}-{claimed.id}", kind=claimed.kind, attempt=claimed.attempt):
                result = await self._run(claimed)
                await self._finish(claimed, result)
            processed += 1
        return processed

    async def _claim(self) -> ClaimedMessage | None:
        table = self._spec.table
        now = self._setup.clock.now()
        async with self._setup.session_factory.begin() as session:
            row = await session.scalar(
                select(table)
                .where(table.status == QueueStatus.PENDING, or_(table.run_after.is_(None), table.run_after <= now))
                .order_by(table.id)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if row is None:
                return None
            row.status = QueueStatus.RUNNING
            row.attempts += 1
            row.started_at = now
            row.run_after = None
            return ClaimedMessage(id=row.id, kind=row.kind, payload=dict(row.payload), attempt=row.attempts)

    @observed(name="queue.run_message", level="info")
    async def _run(self, claimed: ClaimedMessage) -> RunResult:
        result = await self._execute(claimed)
        add_result(status=result.outcome.value)  # the handler's errors are caught here, so the line says how it ended
        return result

    async def _execute(self, claimed: ClaimedMessage) -> RunResult:
        handler = self._handlers.get(claimed.kind)
        if handler is None:
            return RunResult(Outcome.FAILED, f"No handler for kind {claimed.kind!r}")
        context = MessageContext(self._setup.session_factory, self._spec.table, claimed.id, claimed.attempt)
        try:
            await handler.handle(context, claimed.payload)
        except StopRequested:
            return RunResult(Outcome.STOPPED)
        except Exception as exc:  # a broken message must not stop the listener: it is retried or marked failed
            log.error("queue.message_failed", channel=self._spec.channel, message_id=claimed.id, exc_info=exc)
            return RunResult(Outcome.FAILED, str(exc) or type(exc).__name__)
        return RunResult(Outcome.DONE)

    async def _finish(self, claimed: ClaimedMessage, result: RunResult) -> None:
        now = self._setup.clock.now()
        async with self._setup.session_factory.begin() as session:
            row = await session.get_one(self._spec.table, claimed.id)
            row.error = result.error[:MAX_ERROR_LENGTH] if result.error else None
            if result.outcome is Outcome.FAILED and self._should_retry(row, claimed.attempt):
                row.status = QueueStatus.PENDING
                row.run_after = now + self._spec.retry.delay_before(claimed.attempt + 1)
                return
            row.status = QueueStatus(result.outcome.value)
            row.finished_at = now

    def _should_retry(self, row: RowT, attempt: int) -> bool:
        is_stop_requested = isinstance(row, Stoppable) and row.stop_requested
        return attempt < self._spec.retry.max_attempts and not is_stop_requested
