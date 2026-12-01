"""Description of one queue: its table and its retry policy."""

from dataclasses import dataclass
from datetime import timedelta

from app.core.queue.queue_table import QueueMessage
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
