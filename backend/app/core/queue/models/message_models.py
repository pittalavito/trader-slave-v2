"""Types of message: each one has a name and a Pydantic model of its payload, and on the listener side a handler."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from pydantic import BaseModel

from app.core.queue.context import MessageContext


@dataclass(frozen=True, slots=True)
class MessageType[PayloadT: BaseModel]:
    """A type of message of a queue, e.g. MessageType("market_import", MarketImportJob)."""

    name: str
    payload_model: type[PayloadT]


type Handler[PayloadT: BaseModel] = Callable[[MessageContext, PayloadT], Awaitable[None]]


@dataclass(frozen=True, slots=True)
class MessageHandler[PayloadT: BaseModel]:
    """The function that runs the messages of one type, receiving the payload already validated."""

    message_type: MessageType[PayloadT]
    run: Handler[PayloadT]

    async def handle(self, context: MessageContext, raw_payload: dict[str, object]) -> None:
        await self.run(context, self.message_type.payload_model.model_validate(raw_payload))
