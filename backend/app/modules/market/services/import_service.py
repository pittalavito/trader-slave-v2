"""Import of the market data history into the database, one month at a time."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.clients.base import HistoricalDataSource
from app.core.clock import Clock
from app.core.errors import ValidationError
from app.core.observability import observed
from app.core.types import MarketRef, MarketType, Period, Symbol
from app.engine.models import Candle
from app.modules.market.repositories.anomaly_details import CorrectedDetails, PriceTexts
from app.modules.market.repositories.anomaly_repository import AnomalyRepository
from app.modules.market.repositories.candle_repository import CandleRepository, price_values
from app.modules.market.repositories.funding_repository import FundingRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.market.repositories.models import AnomalyKind, CandleRecord, DataAnomaly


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
        """Imports the period [start, end) month by month.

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
        now = self._clock.now()
        period = Period(start, min(end or now, now))
        market = MarketRef(self._archive.source, market_type, symbol)
        market_id, month = await self._prepare(market, period)
        written = 0
        while month < period.end:
            month_end = _next_month(month)
            month_period = Period(max(month, period.start), min(month_end, period.end))
            written += await self._import_month(market_id, market, month_period, is_closed=month_end <= now)
            month = month_end
        async with self._session_factory() as session:
            await CandleRepository(session).refresh_timeframes(period)
        return written

    async def _prepare(self, market: MarketRef, period: Period) -> tuple[int, datetime]:
        """Creates the market if needed; returns its id and the first month to import."""
        async with self._session_factory.begin() as session:
            market_id = await MarketRepository(session).get_or_create(market)
            first, last = await CandleRepository(session).bounds(market_id, period)
        # Resume from the month of the last stored candle (it may be incomplete), but only if the stored data
        # already starts in the first month of the period: otherwise older months are missing and the period
        # is imported from the start. Months already stored are simply overwritten.
        if first is not None and last is not None and _month_start(first) <= _month_start(period.start):
            return market_id, _month_start(last)
        return market_id, _month_start(period.start)

    async def _import_month(self, market_id: int, market: MarketRef, period: Period, is_closed: bool) -> int:
        symbol, market_type = market.symbol, market.market_type
        candles = await self._archive.fetch_candles(symbol, market_type, period.start, period.end) if is_closed else []
        source = self._archive if candles else self._api  # month not in the archive yet: ask the API
        if not candles:
            candles = await self._api.fetch_candles(symbol, market_type, period.start, period.end)
        is_perpetual = market_type is MarketType.PERPETUAL
        funding = await source.fetch_funding(symbol, period.start, period.end) if is_perpetual else []
        async with self._session_factory.begin() as session:
            candle_repository = CandleRepository(session)
            stored = await candle_repository.stored_between(market_id, period)
            AnomalyRepository(session).add_all(_corrections(market_id, stored, candles))
            await candle_repository.upsert(market_id, candles)
            await FundingRepository(session).upsert(market_id, funding)
        return len(candles)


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


def _month_start(moment: datetime) -> datetime:
    return datetime(moment.year, moment.month, 1, tzinfo=UTC)


def _next_month(month: datetime) -> datetime:
    return datetime(month.year + month.month // 12, month.month % 12 + 1, 1, tzinfo=UTC)
