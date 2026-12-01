"""Stored queues on Postgres, shared by every process (engine commands, long jobs, future queues).

Each queue has its own table (columns from `QueueMessage`, plus `HasProgress` / `Stoppable` when it needs them)
and a NOTIFY channel named like the table. The API writes a row with `QueueSender` and the listening
process runs it with `QueueListener`; rows stay stored, so nothing is lost if the listener is down.
"""

from app.core.queue.context import MessageContext, Progress, RunControl, StopRequested
from app.core.queue.kinds import KindHandler, MessageKind
from app.core.queue.listener import ListenerSetup, QueueListener
from app.core.queue.queue_table import HasProgress, QueueMessage, QueueStatus, Stoppable
from app.core.queue.sender import QueueSender
from app.core.queue.spec import QueueSpec, RetryPolicy

__all__ = [
    "HasProgress",
    "KindHandler",
    "ListenerSetup",
    "MessageContext",
    "MessageKind",
    "Progress",
    "QueueListener",
    "QueueMessage",
    "QueueSender",
    "QueueSpec",
    "QueueStatus",
    "RetryPolicy",
    "RunControl",
    "StopRequested",
    "Stoppable",
]
