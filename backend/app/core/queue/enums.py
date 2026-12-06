"""Fixed choices of the stored queues."""

from enum import StrEnum


class QueueStatus(StrEnum):
    PENDING = "pending"  # waiting to run (new, or waiting for the next attempt)
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"  # failed at the last attempt
    STOPPED = "stopped"  # stopped on request (Stoppable queues only)


FINISHED_STATUSES = frozenset({QueueStatus.DONE, QueueStatus.FAILED, QueueStatus.STOPPED})


class OutcomeType(StrEnum):
    DONE = "done"
    STOPPED = "stopped"
    FAILED = "failed"
