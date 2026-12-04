"""Commands from the API to the engine: a stored queue (see app.core.queue) on the `engine_commands` table.

The API calls `send_command` inside its transaction; the engine runs a `QueueListener` on `ENGINE_QUEUE`
with one handler per kind. A command is tried once: stopping or starting twice by accident is worse
than reporting the failure.
"""

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.queue import MessageKind, QueueMessage, QueueSender, QueueSpec, RetryPolicy
from app.core.types import CommandId
from app.db.base import Base


class EngineCommand(QueueMessage, Base):
    __tablename__ = "engine_commands"


class PortfolioCommand(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)

    portfolio_id: int


class NoPayload(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)


START_PORTFOLIO = MessageKind("start", PortfolioCommand)
STOP_PORTFOLIO = MessageKind("stop", PortfolioCommand)
EMERGENCY_STOP = MessageKind("emergency_stop", NoPayload)
RELOAD = MessageKind("reload", NoPayload)
ALL_COMMANDS = (START_PORTFOLIO, STOP_PORTFOLIO, EMERGENCY_STOP, RELOAD)

ENGINE_QUEUE = QueueSpec(EngineCommand, RetryPolicy(max_attempts=1))


async def send_command[PayloadT: BaseModel](session: AsyncSession, kind: MessageKind[PayloadT], payload: PayloadT) -> CommandId:
    """Stores a command and wakes the engine up; the engine sees it only after the commit.

    Returns:
        The id of the stored command.
    """
    command = await QueueSender(ENGINE_QUEUE).send(session, kind, payload)
    return CommandId(command.id)
