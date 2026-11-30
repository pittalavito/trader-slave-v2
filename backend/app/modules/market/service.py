"""Import of the market data history into the database, one month at a time."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.clients.base import HistoricalDataSource
from app.core.clock import Clock
from app.core.errors import ValidationError
from app.core.observability import observed
from app.core.types import MarketType, Symbol
from app.engine.models import Candle
from app.modules.market.models import AnomalyKind, CandleRecord, DataAnomaly
from app.modules.market.repository import MarketRepository, price_values, refresh_timeframes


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
        """Imports the period [start, end), end = now by default; returns the number of candles written."""
        now = self._clock.now()
        end = min(end or now, now)
        async with self._session_factory.begin() as session:
            repo = MarketRepository(session)
            market_id = await repo.get_or_create_market(self._archive.source, market_type, symbol)
            first, last = await repo.candle_bounds(market_id, start, end)
        # Resume from the month of the last stored candle (it may be incomplete), but only if the stored data
        # already starts in the first month of the period: otherwise older months are missing and the period
        # is imported from the start. Months already stored are simply overwritten.
        if first is not None and last is not None and _month_start(first) <= _month_start(start):
            month = _month_start(last)
        else:
            month = _month_start(start)
        written = 0
        while month < end:
            month_end = _next_month(month)
            written += await self._import_month(
                market_id, symbol, market_type, max(month, start), min(month_end, end), closed=month_end <= now
            )
            month = month_end
        await refresh_timeframes(self._session_factory, start, end)
        return written

    async def _import_month(
        self, market_id: int, symbol: Symbol, market_type: MarketType, start: datetime, end: datetime, closed: bool
    ) -> int:
        candles = await self._archive.fetch_candles(symbol, market_type, start, end) if closed else []
        source = self._archive if candles else self._api  # month not in the archive yet: ask the API
        if not candles:
            candles = await self._api.fetch_candles(symbol, market_type, start, end)
        funding = await source.fetch_funding(symbol, start, end) if market_type is MarketType.PERPETUAL else []
        async with self._session_factory.begin() as session:
            repo = MarketRepository(session)
            stored = await repo.candles_between(market_id, start, end)
            repo.add_anomalies(_corrections(market_id, stored, candles))
            await repo.upsert_candles(market_id, candles)
            await repo.upsert_funding(market_id, funding)
        return len(candles)


def _corrections(market_id: int, stored: dict[datetime, CandleRecord], candles: list[Candle]) -> list[DataAnomaly]:
    anomalies = []
    for candle in candles:
        old = stored.get(candle.open_time)
        if old is not None and price_values(old) != price_values(candle):
            anomalies.append(
                DataAnomaly(
                    market_id=market_id,
                    kind=AnomalyKind.CORRECTED,
                    start_time=candle.open_time,
                    end_time=candle.open_time,
                    details={"old": _as_text(old), "new": _as_text(candle)},
                    note="The source returned different values for a stored candle",
                )
            )
    return anomalies


def _as_text(item: Candle | CandleRecord) -> dict[str, str]:
    return {name: str(value) for name, value in price_values(item).items()}


def _month_start(moment: datetime) -> datetime:
    return datetime(moment.year, moment.month, 1, tzinfo=UTC)


def _next_month(month: datetime) -> datetime:
    return datetime(month.year + month.month // 12, month.month % 12 + 1, 1, tzinfo=UTC)
