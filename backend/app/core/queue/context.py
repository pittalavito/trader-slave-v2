"""What a handler can do with the message it is running: report progress and check for a stop request."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.queue.queue_table import MAX_PROGRESS_LABEL_LENGTH, HasProgress, QueueMessage, Stoppable


class StopRequested(Exception):  # a signal, not an error: the message ends as "stopped"
    """Raised by `check_stop` when someone asked to stop; the listener marks the message stopped."""


@dataclass(frozen=True, slots=True)
class Progress:
    """How much is done, e.g. Progress(14, 36, "BTC/USDT perpetual 2026-03", {"candles_written": 600000})."""

    done: int
    total: int
    label: str
    counts: Mapping[str, int] = field(default_factory=dict)


class RunControl(Protocol):
    """What long work needs from whoever runs it: a queue message (MessageContext) or a terminal command."""

    async def report_progress(self, progress: Progress) -> None: ...

    async def check_stop(self) -> None: ...


@dataclass(frozen=True, slots=True)
class MessageContext:
    """The running message. Each call uses its own short transaction, so the page sees progress right away."""

    session_factory: async_sessionmaker[AsyncSession]
    table: type[QueueMessage]
    message_id: int
    attempt: int

    async def report_progress(self, progress: Progress) -> None:
        """Saves how much is done. Only for HasProgress queues."""
        if not issubclass(self.table, HasProgress):
            raise TypeError(f"{self.table.__name__} has no progress columns")
        values = {
            "progress_done": progress.done,
            "progress_total": progress.total,
            "progress_label": progress.label[:MAX_PROGRESS_LABEL_LENGTH],
            "progress_counts": dict(progress.counts),
        }
        async with self.session_factory.begin() as session:
            await session.execute(update(self.table).where(self.table.id == self.message_id).values(**values))

    async def check_stop(self) -> None:
        """Call it at safe points (e.g. after each month). Only for Stoppable queues.

        Raises:
            StopRequested: Someone asked to stop this message.
        """
        if not issubclass(self.table, Stoppable):
            raise TypeError(f"{self.table.__name__} cannot be stopped")
        async with self.session_factory() as session:
            is_stop_requested = await session.scalar(select(self.table.stop_requested).where(self.table.id == self.message_id))
        if is_stop_requested:
            raise StopRequested
