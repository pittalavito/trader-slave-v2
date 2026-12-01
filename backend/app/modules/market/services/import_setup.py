"""Builds the market import pieces with the real Binance sources: used by the jobs process and the terminal."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx

from app.clients.binance.api import BinanceApi
from app.clients.binance.archive import BinanceArchive
from app.core.container import Container
from app.modules.market.repositories.models.query_params import QualityThresholds
from app.modules.market.services.import_run_service import MarketImportRunner
from app.modules.market.services.import_service import MarketImporter
from app.modules.market.services.quality_service import QualityChecker

HTTP_TIMEOUT_SECONDS = 60  # one monthly archive file can take a while to download


def quality_checker(container: Container) -> QualityChecker:
    settings = container.settings
    thresholds = QualityThresholds(max_move=settings.quality_max_move, max_range=settings.quality_max_range)
    return QualityChecker(container.session_factory, thresholds)


@asynccontextmanager
async def open_import_runner(container: Container) -> AsyncIterator[MarketImportRunner]:
    """A runner reading from the Binance archive and API; the network connections are closed at the end."""
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as http:
        api = BinanceApi()
        try:
            importer = MarketImporter(container.session_factory, BinanceArchive(http), api, container.clock)
            yield MarketImportRunner(importer, quality_checker(container), container.clock)
        finally:
            await api.close()
