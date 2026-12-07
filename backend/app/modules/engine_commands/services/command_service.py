"""Sending commands to the engine: a stored queue (see app.core.queue) on the `engine_commands` table.

The API calls `send_command` inside its transaction; the engine runs a `QueueListener` on `ENGINE_QUEUE`
with one handler per message type (the commands the engine understands are in services/models/command_models.py). A command
is tried once: stopping or starting twice by accident is worse than reporting the failure.
"""

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models.id_models import CommandId
from app.core.queue import MessageType, QueueSender, QueueSpec, RetryPolicy
from app.modules.engine_commands.repositories.models.tables import EngineCommand

ENGINE_QUEUE = QueueSpec(EngineCommand, RetryPolicy(max_attempts=1))


async def send_command[PayloadT: BaseModel](session: AsyncSession, message_type: MessageType[PayloadT], payload: PayloadT) -> CommandId:
    """Stores a command and wakes the engine up; the engine sees it only after the commit.

    Returns:
        The id of the stored command.
    """
    command = await QueueSender(ENGINE_QUEUE).send(session, message_type, payload)
    return CommandId(command.id)
