"""API side of a queue: stores a message and wakes the listener up."""

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.observability import observed
from app.core.queue.models.message_models import MessageType
from app.core.queue.models.queue_models import QueueSpec
from app.core.queue.models.tables import QueueMessage


class QueueSender[RowT: QueueMessage]:
    def __init__(self, spec: QueueSpec[RowT]) -> None:
        self._spec = spec

    @observed(name="queue.send")
    async def send[PayloadT: BaseModel](self, session: AsyncSession, message_type: MessageType[PayloadT], payload: PayloadT) -> RowT:
        """Stores a message and notifies the listener.

        Call it inside a transaction: the listener sees the message only after the commit.

        Returns:
            The stored row, with its id.
        """
        row = self._spec.table()
        row.message_type = message_type.name
        row.payload = payload.model_dump(mode="json")
        session.add(row)
        await session.flush()
        # NOTIFY is only delivered on commit: the listener never sees an uncommitted message.
        await session.execute(text("SELECT pg_notify(:channel, :id)"), {"channel": self._spec.channel, "id": str(row.id)})
        return row
