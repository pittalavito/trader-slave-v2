"""Reading the stored market data: candles in blocks for the backtest, funding, and the data summary."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import column, select, table, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import NotFoundError
from app.core.types import MarketRef, MarketType, Period, Symbol, Timeframe
from app.engine.models import Candle, Funding
from app.modules.market.models import FundingRate, Market
from app.modules.market.repository import TIMEFRAME_VIEWS

# Candles read per query: one month of 1-minute candles is about 43,000 rows.
DEFAULT_BLOCK = timedelta(days=30)

# Columns of the candles table and of its timeframe views, in the order of the Candle fields (after the symbol).
_CANDLE_FIELDS = ("open_time", "open", "high", "low", "close", "volume", "approximated")
_COLUMNS = ("market_id", *_CANDLE_FIELDS)

_SUMMARY = text("""
    SELECT m.id, m.source, m.market_type, m.symbol, c.first_time, c.last_time, coalesce(c.candles, 0) AS candles,
           (SELECT count(*) FROM data_anomalies a WHERE a.market_id = m.id AND a.kind = 'gap' AND a.status = 'to_review') AS gaps,
           (SELECT count(*) FROM data_anomalies a WHERE a.market_id = m.id AND a.kind <> 'gap' AND a.status = 'to_review') AS suspicious
    FROM markets m
    LEFT JOIN LATERAL (SELECT min(open_time) AS first_time, max(open_time) AS last_time, count(*) AS candles
                       FROM candles WHERE market_id = m.id) c ON true
    ORDER BY m.source, m.symbol, m.market_type
""")


@dataclass(frozen=True, slots=True)
class MarketSummary:
    market_id: int
    source: str
    market_type: MarketType
    symbol: str
    first_time: datetime | None
    last_time: datetime | None
    candles: int
    gaps_to_review: int  # gaps still waiting for a decision
    suspicious_to_review: int  # suspicious or corrected candles still waiting for a decision


class MarketDataReader:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def candles(
        self, market: MarketRef, timeframe: Timeframe, period: Period, block: timedelta = DEFAULT_BLOCK
    ) -> AsyncIterator[list[Candle]]:
        """Complete candles of the period in time order, one block at a time, so 5 years never sit in memory at once.

        A candle is returned only if it also ends within the period, so a strategy never sees one still open.

        Raises:
            NotFoundError: The market is not stored.
        """
        # Lightweight table description: SQLAlchemy quotes the name, no SQL is built from strings.
        source_table = table("candles" if timeframe is Timeframe.M1 else TIMEFRAME_VIEWS[timeframe], *(column(name) for name in _COLUMNS))
        market_id = await self._market_id(market)
        # Only complete candles: with end 10:30 the 1h candle 10:00-11:00 is left out.
        last_open_time = period.end - timedelta(seconds=timeframe.seconds)
        start = period.start
        while start < period.end:
            block_end = min(start + block, period.end)
            query = (
                select(*(source_table.c[name] for name in _CANDLE_FIELDS))
                .where(
                    source_table.c.market_id == market_id,
                    source_table.c.open_time >= start,
                    source_table.c.open_time < block_end,
                    source_table.c.open_time <= last_open_time,
                )
                .order_by(source_table.c.open_time)
            )
            async with self._session_factory() as session:
                rows = await session.execute(query)
                candles = [Candle(market.symbol, *row) for row in rows]
            if candles:
                yield candles
            start = block_end

    async def funding(self, source: str, symbol: Symbol, start: datetime, end: datetime) -> list[Funding]:
        market_id = await self._market_id(MarketRef(source, MarketType.PERPETUAL, symbol))
        async with self._session_factory() as session:
            rows = await session.scalars(
                select(FundingRate)
                .where(FundingRate.market_id == market_id, FundingRate.funding_time >= start, FundingRate.funding_time < end)
                .order_by(FundingRate.funding_time)
            )
            return [Funding(symbol, row.funding_time, row.rate) for row in rows]

    async def summary(self) -> list[MarketSummary]:
        async with self._session_factory() as session:
            rows = await session.execute(_SUMMARY)
            return [MarketSummary(row[0], row[1], MarketType(row[2]), *row[3:]) for row in rows]

    async def _market_id(self, market: MarketRef) -> int:
        async with self._session_factory() as session:
            market_id = await session.scalar(
                select(Market.id).where(
                    Market.source == market.source, Market.market_type == market.market_type, Market.symbol == str(market.symbol)
                )
            )
        if market_id is None:
            details = {"source": market.source, "market_type": market.market_type, "symbol": str(market.symbol)}
            raise NotFoundError("Market not found", details=details)
        return market_id
