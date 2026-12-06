"""The commands the engine understands, with their payloads. They travel in the `engine_commands` queue
(sent with app.modules.engine_commands.services.command_service.send_command)."""

from pydantic import BaseModel, ConfigDict

from app.core.queue import MessageType


class PortfolioCommand(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)

    portfolio_id: int


class NoPayload(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)


START_PORTFOLIO = MessageType("start", PortfolioCommand)
STOP_PORTFOLIO = MessageType("stop", PortfolioCommand)
EMERGENCY_STOP = MessageType("emergency_stop", NoPayload)
RELOAD = MessageType("reload", NoPayload)
ALL_COMMANDS = (START_PORTFOLIO, STOP_PORTFOLIO, EMERGENCY_STOP, RELOAD)
