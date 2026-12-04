"""Import of the market data history into the database, one month at a time."""

import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.clients.base import HistoricalDataSource
from app.core.clock import Clock
from app.core.errors import ValidationError
from app.core.observability import add_result, observed
from app.core.types import MarketRef, MarketType, Period, Symbol
from app.engine.contract.models import Candle, Funding
from app.modules.market.repositories.anomaly_repository import AnomalyRepository
from app.modules.market.repositories.candle_repository import CandleRepository, price_values
from app.modules.market.repositories.funding_repository import FundingRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.market.repositories.models.tables import AnomalyKind, CandleRecord, CorrectedDetails, DataAnomaly, PriceTexts


@dataclass(frozen=True, slots=True)
class ImportedMonth:
    """One month saved: its first moment (UTC) and how many candles were written."""

    market_id: int
    month: datetime
    candles: int


class MarketImporter:
    """Downloads candles (and funding for perpetuals) and stores them month by month.

    Closed months come from the archive, the current month from the API. Every month
    is saved in its own transaction, so an interrupted import restarts from the last
    month stored. A candle the source changed since we stored it is overwritten and
    recorded as a "corrected" anomaly. At the end the derived timeframes are refreshed.
    """

    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], archive: HistoricalDataSource, api: HistoricalDataSource, clock: Clock
    ) -> None:
        if archive.source != api.source:
            raise ValidationError("Archive and API must be the same source", details={"archive": archive.source, "api": api.source})
        self._session_factory = session_factory
        self._archive = archive
        self._api = api
        self._clock = clock

    @observed(name="market.import_history", fields=["symbol", "market_type", "start", "end"])
    async def import_history(self, symbol: Symbol, market_type: MarketType, start: datetime, end: datetime | None = None) -> int:
        """Imports the period [start, end) month by month, then refreshes the derived timeframes.

        Args:
            symbol: The pair, e.g. BTC/USDT.
            market_type: Spot or perpetual; funding rates are imported for perpetuals only.
            start: First moment to import (UTC).
            end: First moment not imported; now by default, and never later than now.

        Returns:
            The number of candles written.

        Raises:
            ExternalServiceError: The archive or the API failed.
        """
        written = 0
        async for month in self.import_months(symbol, market_type, start, end):
            written += month.candles
        await self.refresh_timeframes(Period(start, min(end or self._clock.now(), self._clock.now())))
        return written

    async def import_months(
        self, symbol: Symbol, market_type: MarketType, start: datetime, end: datetime | None = None
    ) -> AsyncIterator[ImportedMonth]:
        """Like `import_history`, but yields after each month saved and does not refresh the derived timeframes.

        Whoever stops in the middle (e.g. a job stopped on request) must call `refresh_timeframes` itself.
        Months already stored are skipped, except the last one (it may be incomplete).
        A locked market is imported only after its locked history: nothing before `locked_until` is written.
        """
        now = self._clock.now()
        market = MarketRef(self._archive.source, market_type, symbol)
        market_id, locked_until = await self._market(market)
        period = _unlocked_part(Period(start, min(end or now, now)), locked_until)
        if period.start >= period.end:
            return
        month = await self._first_month(market_id, period)
        while month < period.end:
            month_end = _next_month(month)
            month_period = Period(max(month, period.start), min(month_end, period.end))
            written = await self._import_month(market_id, market, month_period, is_closed=month_end <= now)
            yield ImportedMonth(market_id=market_id, month=month, candles=written)
            month = month_end

    @observed(name="market.refresh_timeframes", fields=["period"], level="info")
    async def refresh_timeframes(self, period: Period) -> None:
        """Recomputes the derived timeframes (3m ... 1d) of the period from the 1-minute candles."""
        async with self._session_factory() as session:
            await CandleRepository(session).refresh_timeframes(period)

    async def market_id(self, symbol: Symbol, market_type: MarketType) -> int:
        """Id of a market of this source.

        Raises:
            NotFoundError: The market was never imported.
        """
        async with self._session_factory() as session:
            return await MarketRepository(session).get_id(MarketRef(self._archive.source, market_type, symbol))

    async def _market(self, market: MarketRef) -> tuple[int, datetime | None]:
        """Creates the market if needed; returns its id and the end of its locked history (None if not locked)."""
        async with self._session_factory.begin() as session:
            markets = MarketRepository(session)
            market_id = await markets.get_or_create(market)
            return market_id, (await markets.get_one(market_id)).locked_until

    async def _first_month(self, market_id: int, period: Period) -> datetime:
        """The first month to import: the month of the last stored candle if the period is already stored from its start."""
        async with self._session_factory() as session:
            first, last = await CandleRepository(session).bounds(market_id, period)
        # Resume from the month of the last stored candle (it may be incomplete), but only if the stored data
        # already starts in the first month of the period: otherwise older months are missing and the period
        # is imported from the start. Months already stored are simply overwritten.
        if first is not None and last is not None and _month_start(first) <= _month_start(period.start):
            return _month_start(last)
        return _month_start(period.start)

    @observed(name="market.import_month", fields=["market_id", "period"], level="info")
    async def _import_month(self, market_id: int, market: MarketRef, period: Period, is_closed: bool) -> int:
        started_at = time.perf_counter()
        candles, funding = await self._fetch_month(market, period, is_closed)
        downloaded_at = time.perf_counter()
        async with self._session_factory.begin() as session:
            candle_repository = CandleRepository(session)
            stored = await candle_repository.stored_between(market_id, period)
            AnomalyRepository(session).add_all(_corrections(market_id, stored, candles))
            changed = await candle_repository.upsert(market_id, candles)
            await FundingRepository(session).upsert(market_id, funding)
        add_result(
            candles=len(candles),
            candles_changed=changed,
            download_ms=_elapsed_ms(started_at, downloaded_at),
            save_ms=_elapsed_ms(downloaded_at, time.perf_counter()),
        )
        return len(candles)

    async def _fetch_month(self, market: MarketRef, period: Period, is_closed: bool) -> tuple[list[Candle], list[Funding]]:
        """Candles (and funding for perpetuals) of the month: from the archive if closed, else (or if missing) from the API."""
        symbol, market_type = market.symbol, market.market_type
        candles = await self._archive.fetch_candles(symbol, market_type, period.start, period.end) if is_closed else []
        source = self._archive if candles else self._api  # month not in the archive yet: ask the API
        if not candles:
            candles = await self._api.fetch_candles(symbol, market_type, period.start, period.end)
        add_result(source="archive" if source is self._archive else "api")
        is_perpetual = market_type is MarketType.PERPETUAL
        funding = await source.fetch_funding(symbol, period.start, period.end) if is_perpetual else []
        return candles, funding


def _corrections(market_id: int, stored: dict[datetime, CandleRecord], candles: list[Candle]) -> list[DataAnomaly]:
    anomalies: list[DataAnomaly] = []
    for candle in candles:
        old = stored.get(candle.open_time)
        if old is not None and price_values(old) != price_values(candle):
            anomalies.append(
                DataAnomaly(
                    market_id=market_id,
                    kind=AnomalyKind.CORRECTED,
                    start_time=candle.open_time,
                    end_time=candle.open_time,
                    details=CorrectedDetails(old=_price_texts(old), new=_price_texts(candle)),
                    note="The source returned different values for a stored candle",
                )
            )
    return anomalies


def _price_texts(candle: Candle | CandleRecord) -> PriceTexts:
    prices = price_values(candle)
    return PriceTexts(
        open=str(prices["open"]), high=str(prices["high"]), low=str(prices["low"]), close=str(prices["close"]), volume=str(prices["volume"])
    )


def _unlocked_part(period: Period, locked_until: datetime | None) -> Period:
    """The part of the period after the locked history; empty (start = end) if all of it is locked."""
    if locked_until is None or locked_until <= period.start:
        return period
    start = min(locked_until, period.end)
    return Period(start, period.end)


def _elapsed_ms(start: float, end: float) -> float:
    return round((end - start) * 1000, 1)


def _month_start(moment: datetime) -> datetime:
    return datetime(moment.year, moment.month, 1, tzinfo=UTC)


def _next_month(month: datetime) -> datetime:
    return datetime(month.year + month.month // 12, month.month % 12 + 1, 1, tzinfo=UTC)
