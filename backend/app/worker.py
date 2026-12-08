"""Engine process: separate from the API and always running.

For now it listens for commands from the API and logs a heartbeat on every tick.
From the "24/7 simulation" phase on it will run the active strategies at the
close of every candle.
"""

import asyncio
import contextlib

from pydantic import BaseModel

import app.db.models  # noqa: F401  (every table, so foreign keys between areas resolve in this process)
from app.core.config import get_settings
from app.core.container import Container, build_container
from app.core.observability import configure_observability, get_logger
from app.core.queue import ListenerSetup, MessageContext, MessageHandler, QueueListener
from app.core.runtime import run_async, stop_event_on_signals
from app.modules.engine_commands.services.command_service import ENGINE_QUEUE
from app.modules.engine_commands.services.models.command_models import ALL_COMMANDS

log = get_logger("worker")


async def log_command(context: MessageContext, payload: BaseModel) -> None:
    # Bots arrive in later phases: for now every command is only logged.
    log.info("engine.command_received", command_id=context.message_id, payload=payload.model_dump(mode="json"))


async def heartbeat(container: Container, stop: asyncio.Event) -> None:
    tick = container.settings.engine_tick_seconds
    while not stop.is_set():
        log.info("engine.tick", active_bots=0, at=container.clock.now().isoformat())
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=tick)


async def main() -> None:
    settings = get_settings()
    configure_observability(level=settings.log_level, json_logs=settings.is_production, otel_console=settings.otel_console)
    container = build_container(settings)
    stop = stop_event_on_signals()
    setup = ListenerSetup(container.session_factory, settings.database_url, container.clock)
    listener = QueueListener(setup, ENGINE_QUEUE, [MessageHandler(command, log_command) for command in ALL_COMMANDS])
    log.info("engine.started", tick_seconds=settings.engine_tick_seconds)
    try:
        await asyncio.gather(listener.run(stop), heartbeat(container, stop))
    finally:
        await container.close()
        log.info("engine.stopped")


if __name__ == "__main__":
    run_async(main())
