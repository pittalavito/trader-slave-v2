"""A whole market import as one piece of work: several markets, progress after each month, stop between months,
quality checks at the end. Run by the jobs process (job type "market_import") and by the terminal command."""

from datetime import UTC, date, datetime, time

from app.core.clock import Clock
from app.core.models.enums import MarketType
from app.core.models.value_models import Period, Symbol
from app.core.observability import add_result, observed
from app.core.queue import Progress, RunControl
from app.modules.market.services.import_service import ImportService
from app.modules.market.services.models.import_run_models import (
    ANOMALIES_FOUND,
    CANDLES_WRITTEN,
    MARKET_NUMBER,
    MONTH_NUMBER,
    MONTHS_PER_MARKET,
    ImportTotals,
    MarketImportJob,
    MarketsPlan,
    months_between,
)
from app.modules.market.services.quality_service import QualityService


async def run_import_job(runner: "ImportRunService", request: MarketImportJob, control: RunControl) -> ImportTotals:
    """The work of one "market_import" job."""
    return await runner.run(request.markets(), request.since, control)


class ImportRunService:
    def __init__(self, importer: ImportService, quality: QualityService, clock: Clock) -> None:
        self._importer = importer
        self._quality = quality
        self._clock = clock

    @observed(name="market.run_import", level="info")
    async def run(self, markets: list[tuple[Symbol, MarketType]], since: date, control: RunControl) -> ImportTotals:
        """Imports the markets from `since` (UTC) to now, one after the other, then checks the quality of what was imported.

        Raises:
            StopRequested: `control` reported a stop; the derived timeframes are refreshed anyway.
            ExternalServiceError: The archive or the API failed (an import restarted later resumes from the last month).
        """
        start = datetime.combine(since, time(), tzinfo=UTC)
        period = Period(start, self._clock.now())
        plan = MarketsPlan(markets, period, months_between(start, period.end) + 1)
        written = 0
        try:
            for index in range(len(plan.markets)):
                written = await self._import_market(plan, index, written, control)
        finally:
            await self._importer.refresh_timeframes(period)
        anomalies = await self._check_quality(plan)
        counts = {CANDLES_WRITTEN: written, ANOMALIES_FOUND: anomalies}
        await control.report_progress(Progress(plan.total_months, plan.total_months, "", counts))
        add_result(**counts)
        return ImportTotals(written, anomalies)

    async def _import_market(self, plan: MarketsPlan, index: int, written: int, control: RunControl) -> int:
        """Imports one market, reporting after each month; returns the candles written so far in the whole run."""
        symbol, market_type = plan.markets[index]
        months = self._importer.import_months(symbol, market_type, plan.period.start, plan.period.end)
        async for month in months:
            written += month.candles
            label = f"{symbol} {market_type.value} {month.month:%Y-%m}"
            counts = {
                CANDLES_WRITTEN: written,
                MARKET_NUMBER: index + 1,
                MONTH_NUMBER: months_between(plan.period.start, month.month) + 1,
                MONTHS_PER_MARKET: plan.months_per_market,
            }
            await control.report_progress(Progress(plan.months_done(index, month.month), plan.total_months, label, counts))
            await control.check_stop()
        return written

    async def _check_quality(self, plan: MarketsPlan) -> int:
        found = 0
        for symbol, market_type in plan.markets:
            market_id = await self._importer.market_id(symbol, market_type)
            found += await self._quality.check(market_id, plan.period)
        return found
