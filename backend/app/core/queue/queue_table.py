"""Columns shared by every queue table, and the optional add-ons for progress and stop requests.

A queue table inherits `QueueMessage` and, only if it needs them, `HasProgress` and `Stoppable`:

    class Job(QueueMessage, HasProgress, Stoppable, Base):
        __tablename__ = "jobs"
"""

from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import Boolean, DateTime, Enum, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import TimestampMixin

MAX_ERROR_LENGTH = 2000
MAX_KIND_LENGTH = 64
MAX_PROGRESS_LABEL_LENGTH = 200


class QueueStatus(StrEnum):
    PENDING = "pending"  # waiting to run (new, or waiting for the next attempt)
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"  # failed at the last attempt
    STOPPED = "stopped"  # stopped on request (Stoppable queues only)


FINISHED_STATUSES = frozenset({QueueStatus.DONE, QueueStatus.FAILED, QueueStatus.STOPPED})


def _enum_values(enum: type[StrEnum]) -> list[str]:
    return [member.value for member in enum]


class QueueMessage(TimestampMixin):
    """One message of a queue: what to run (kind + payload), its status and its attempts."""

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(MAX_KIND_LENGTH))
    # Stored as JSON; it is always written and read through the Pydantic model of its kind (see MessageKind).
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}")
    status: Mapped[QueueStatus] = mapped_column(
        Enum(QueueStatus, native_enum=False, length=20, values_callable=_enum_values),
        default=QueueStatus.PENDING,
        server_default=QueueStatus.PENDING.value,
        index=True,
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    run_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # set while waiting for a retry
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(String(MAX_ERROR_LENGTH))

    @property
    def is_finished(self) -> bool:
        return self.status in FINISHED_STATUSES


class HasProgress:
    """Add-on: how much of the work is done, e.g. 14 of 36 months, with a short readable label and running totals."""

    progress_done: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    progress_total: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    progress_label: Mapped[str | None] = mapped_column(String(MAX_PROGRESS_LABEL_LENGTH))
    # Running totals by name, e.g. {"candles_written": 120000}: numbers the page shows next to the progress.
    progress_counts: Mapped[dict[str, int]] = mapped_column(JSONB, default=dict, server_default="{}")


class Stoppable:
    """Add-on: someone asked to stop; the handler stops at its next safe point (see MessageContext.check_stop)."""

    stop_requested: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
