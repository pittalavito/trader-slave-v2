"""The jobs of the backtest area that the jobs process runs from the queue: one backtest run."""

from typing import Any

from app.core.container import Container
from app.core.queue import MessageContext, MessageHandler
from app.modules.backtest.services.backtest_service import BacktestService
from app.modules.backtest.services.models.backtest_models import BACKTEST, BacktestJob


def job_handlers(container: Container) -> list[MessageHandler[Any]]:
    """One handler per job of the area."""

    async def backtest(context: MessageContext, job: BacktestJob) -> None:
        await BacktestService(container.session_factory, container.clock).run(job.run_id, context)

    return [MessageHandler(BACKTEST, backtest)]
