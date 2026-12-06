import asyncio

from sqlalchemy import select

from app.core.clock import SimulatedClock
from app.core.container import Container
from app.core.queue import ListenerSetup, MessageContext, MessageHandler, QueueListener, QueueStatus
from app.modules.engine_commands.repositories.models.tables import EngineCommand
from app.modules.engine_commands.services.command_service import ENGINE_QUEUE, send_command
from app.modules.engine_commands.services.models.command_models import START_PORTFOLIO, STOP_PORTFOLIO, PortfolioCommand


def _setup(container: Container, clock: SimulatedClock) -> ListenerSetup:
    return ListenerSetup(container.session_factory, container.settings.database_url, clock)


async def test_command_reaches_listener_via_notify(container: Container, clock: SimulatedClock) -> None:
    received: list[PortfolioCommand] = []
    handled = asyncio.Event()

    async def stop_portfolio(context: MessageContext, payload: PortfolioCommand) -> None:
        received.append(payload)
        handled.set()

    listener = QueueListener(_setup(container, clock), ENGINE_QUEUE, [MessageHandler(STOP_PORTFOLIO, stop_portfolio)])
    stop = asyncio.Event()
    task = asyncio.create_task(listener.run(stop))
    await asyncio.sleep(0.5)  # give the listener time to start

    async with container.session_factory() as session, session.begin():
        command_id = await send_command(session, STOP_PORTFOLIO, PortfolioCommand(portfolio_id=1))

    await asyncio.wait_for(handled.wait(), timeout=5)
    stop.set()
    await asyncio.wait_for(task, timeout=10)

    assert received == [PortfolioCommand(portfolio_id=1)]
    async with container.session_factory() as session:
        saved = await session.scalar(select(EngineCommand).where(EngineCommand.id == command_id))
    assert saved is not None
    assert saved.status is QueueStatus.DONE
    assert saved.finished_at == clock.now()


async def test_failed_command_is_not_retried(container: Container, clock: SimulatedClock) -> None:
    async def start_portfolio(context: MessageContext, payload: PortfolioCommand) -> None:
        raise RuntimeError("bot inesistente")

    async with container.session_factory() as session, session.begin():
        await send_command(session, START_PORTFOLIO, PortfolioCommand(portfolio_id=7))

    listener = QueueListener(_setup(container, clock), ENGINE_QUEUE, [MessageHandler(START_PORTFOLIO, start_portfolio)])
    assert await listener.process_pending() == 1

    async with container.session_factory() as session:
        saved = (await session.scalars(select(EngineCommand))).one()
    assert saved.status is QueueStatus.FAILED
    assert saved.attempts == 1
    assert saved.error == "bot inesistente"
