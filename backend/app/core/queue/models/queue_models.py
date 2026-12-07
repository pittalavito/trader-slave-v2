"""Data of the stored queues: a queue and its retry policy, progress of a message, what a listener needs and returns."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.core.queue.models.enums import OutcomeType
from app.core.queue.models.tables import QueueMessage
from app.db.base import Base


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """How many times a message is tried; the wait before each new attempt doubles (30 s, 60 s, 120 s...)."""

    max_attempts: int = 1
    first_delay: timedelta = timedelta(seconds=30)

    def delay_before(self, attempt: int) -> timedelta:
        """Wait before attempt number `attempt` (2 for the first retry)."""
        return self.first_delay * (1 << max(attempt - 2, 0))


@dataclass(frozen=True, slots=True)
class QueueSpec[RowT: QueueMessage]:
    """A queue: the table holding its messages and how failures are retried. The NOTIFY channel is the table name."""

    table: type[RowT]
    retry: RetryPolicy = RetryPolicy()

    @property
    def channel(self) -> str:
        table: type[Base] = self.table  # type: ignore[assignment]  # every queue table is also a Base model
        return str(table.__tablename__)


@dataclass(frozen=True, slots=True)
class Progress:
    """How much is done, e.g. Progress(14, 36, "BTC/USDT perpetual 2026-03", {"candles_written": 600000})."""

    done: int
    total: int
    label: str
    counts: Mapping[str, int] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ListenerSetup:
    """What every listener needs from the process that runs it."""

    session_factory: async_sessionmaker[AsyncSession]
    database_url: str
    clock: Clock


@dataclass(frozen=True, slots=True)
class ClaimedMessage:
    id: int
    message_type: str
    payload: dict[str, Any]
    attempt: int


@dataclass(frozen=True, slots=True)
class RunResult:
    outcome: OutcomeType
    error: str | None = None
