"""Jobs process: runs the long jobs (market imports and backtests) one at a time, apart from API and engine.

The API queues a job in the `jobs` table (see app.modules.jobs); this process listens on the queue,
reports progress in the job row (the admin page reads it) and resumes unfinished jobs when it restarts.

uv run python -m app.jobs_worker
"""

from typing import Any

from app.core.config import get_settings
from app.core.container import Container, build_container
from app.core.observability import configure_observability, get_logger
from app.core.queue import KindHandler, ListenerSetup, MessageContext, QueueListener
from app.core.runtime import run_async, stop_event_on_signals
from app.modules.backtest.services.backtest_service import BACKTEST, BacktestRequest, BacktestService
from app.modules.jobs.services.job_service import JOBS_QUEUE
from app.modules.market.schemas import MarketImportRequest
from app.modules.market.services.import_run_service import MARKET_IMPORT, run_import_job
from app.modules.market.services.import_setup import open_import_runner

log = get_logger("jobs_worker")


def job_handlers(container: Container) -> list[KindHandler[Any]]:
    """One handler per job kind."""

    async def market_import(context: MessageContext, request: MarketImportRequest) -> None:
        async with open_import_runner(container) as runner:
            await run_import_job(runner, request, context)

    async def backtest(context: MessageContext, request: BacktestRequest) -> None:
        await BacktestService(container.session_factory, container.clock).run(request.run_id, context)

    return [KindHandler(MARKET_IMPORT, market_import), KindHandler(BACKTEST, backtest)]


async def main() -> None:
    settings = get_settings()
    configure_observability(level=settings.log_level, json_logs=settings.is_production, otel_console=settings.otel_console)
    container = build_container(settings)
    stop = stop_event_on_signals()
    setup = ListenerSetup(container.session_factory, settings.database_url, container.clock)
    log.info("jobs.started")
    try:
        await QueueListener(setup, JOBS_QUEUE, job_handlers(container)).run(stop)
    finally:
        await container.close()
        log.info("jobs.stopped")


if __name__ == "__main__":
    run_async(main())
