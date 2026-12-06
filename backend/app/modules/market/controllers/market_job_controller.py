"""The jobs of the market area that the jobs process runs from the queue: the market import."""

from typing import Any

from app.core.container import Container
from app.core.queue import MessageContext, MessageHandler
from app.modules.market.services.helpers.import_setup import open_import_run_service
from app.modules.market.services.import_run_service import run_import_job
from app.modules.market.services.models.import_run_models import MARKET_IMPORT, MarketImportJob


def job_handlers(container: Container) -> list[MessageHandler[Any]]:
    """One handler per job of the area."""

    async def market_import(context: MessageContext, job: MarketImportJob) -> None:
        async with open_import_run_service(container) as service:
            await run_import_job(service, job, context)

    return [MessageHandler(MARKET_IMPORT, market_import)]
