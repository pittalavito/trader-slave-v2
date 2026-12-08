"""Jobs process: runs the long jobs (market imports and backtests) one at a time, apart from API and engine.

The API queues a job in the `jobs` table (see app.modules.jobs); this process listens on the queue,
reports progress in the job row (the admin page reads it) and resumes unfinished jobs when it restarts.

uv run python -m app.jobs_worker
"""

from typing import Any

import app.db.models  # noqa: F401  (every table, so foreign keys between areas resolve in this process)
from app.core.config import get_settings
from app.core.container import Container, build_container
from app.core.observability import configure_observability, get_logger
from app.core.queue import ListenerSetup, MessageHandler, QueueListener
from app.core.runtime import run_async, stop_event_on_signals
from app.modules.backtest.controllers import backtest_job_controller
from app.modules.jobs.services.job_service import JOBS_QUEUE
from app.modules.market.controllers import market_job_controller

log = get_logger("jobs_worker")


def job_handlers(container: Container) -> list[MessageHandler[Any]]:
    """The handlers of every area: each area lists its jobs in controllers/<area>_job_controller.py."""
    return [*market_job_controller.job_handlers(container), *backtest_job_controller.job_handlers(container)]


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
