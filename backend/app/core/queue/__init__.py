"""Stored queues on Postgres, shared by every process (engine commands, long jobs, future queues).

Each queue has its own table (columns from `QueueMessage`, plus `HasProgress` / `Stoppable` when it needs them)
and a NOTIFY channel named like the table. The API writes a row with `QueueSender` and the listening
process runs it with `QueueListener`; rows stay stored, so nothing is lost if the listener is down.
"""

from app.core.queue.context import MessageContext, StopRequested
from app.core.queue.interfaces import RunControl
from app.core.queue.listener import QueueListener
from app.core.queue.models.enums import QueueStatus
from app.core.queue.models.message_models import MessageHandler, MessageType
from app.core.queue.models.queue_models import ListenerSetup, Progress, QueueSpec, RetryPolicy
from app.core.queue.models.tables import HasProgress, QueueMessage, Stoppable
from app.core.queue.sender import QueueSender

__all__ = [
    "HasProgress",
    "ListenerSetup",
    "MessageContext",
    "MessageHandler",
    "MessageType",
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
