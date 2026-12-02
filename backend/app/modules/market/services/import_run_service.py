"""A whole market import as one piece of work: several markets, progress after each month, stop between months,
quality checks at the end. Run by the jobs process (job kind "market_import") and by the terminal command."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time

from app.core.clock import Clock
from app.core.observability import add_result, observed
from app.core.queue import MessageKind, Progress, RunControl
from app.core.types import MarketType, Period, Symbol
from app.modules.market.schemas import (
    ANOMALIES_FOUND,
    CANDLES_WRITTEN,
    MARKET_NUMBER,
    MONTH_NUMBER,
    MONTHS_PER_MARKET,
    MarketImportRequest,
)
from app.modules.market.services.import_service import MarketImporter
from app.modules.market.services.quality_service import QualityChecker

MARKET_IMPORT = MessageKind("market_import", MarketImportRequest)


@dataclass(frozen=True, slots=True)
class ImportTotals:
    candles_written: int
    anomalies_found: int


@dataclass(frozen=True, slots=True)
class MarketsPlan:
    """The markets of one run and the months each one spans, to compute the progress."""

    markets: list[tuple[Symbol, MarketType]]
    period: Period
    months_per_market: int

    @property
    def total_months(self) -> int:
        return len(self.markets) * self.months_per_market

    def months_done(self, market_index: int, month: datetime) -> int:
        """Months done once `month` of the market at `market_index` is saved."""
        start = self.period.start
        return market_index * self.months_per_market + _months_between(start, month) + 1


async def run_import_job(runner: "MarketImportRunner", request: MarketImportRequest, control: RunControl) -> ImportTotals:
    """The work of one "market_import" job."""
    return await runner.run(request.markets(), request.since, control)


class MarketImportRunner:
    def __init__(self, importer: MarketImporter, quality: QualityChecker, clock: Clock) -> None:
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
        plan = MarketsPlan(markets, period, _months_between(start, period.end) + 1)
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
                MONTH_NUMBER: _months_between(plan.period.start, month.month) + 1,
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


def _months_between(start: datetime, end: datetime) -> int:
    """Whole calendar months from the month of `start` to the month of `end` (0 if they are the same month)."""
    return (end.year - start.year) * 12 + end.month - start.month
