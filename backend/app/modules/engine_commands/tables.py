"""Table of the commands from the API to the engine, read by the engine process (see app.core.queue)."""

from app.core.queue import QueueMessage
from app.db.base import Base


class EngineCommand(QueueMessage, Base):
    __tablename__ = "engine_commands"
