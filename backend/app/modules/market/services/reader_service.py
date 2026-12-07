"""Reading the stored market data: candles in blocks for the backtest, funding, and the data summary."""

from collections.abc import AsyncIterator
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.models.enums import MarketType, Timeframe
from app.core.models.value_models import MarketRef, Period, Symbol
from app.engine.models.market import Candle, Funding
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.funding_repository import FundingRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.market.repositories.models.query_params import CandlePageQuery
from app.modules.market.repositories.models.query_results import MarketSummary

# Candles read per query: one month of 1-minute candles is about 43,000 rows.
DEFAULT_BLOCK = timedelta(days=30)


class ReaderService:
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
        market_id = await self._market_id(market)
        start = period.start
        while start < period.end:
            block_period = Period(start, min(start + block, period.end))
            async with self._session_factory() as session:
                candles = await CandleRepository(session).read(market_id, market.symbol, timeframe, block_period)
            complete = complete_candles(candles, timeframe, period)
            if complete:
                yield complete
            start = block_period.end

    async def funding(self, source: str, symbol: Symbol, period: Period) -> list[Funding]:
        """Funding rates of a perpetual in the period, in time order.

        Raises:
            NotFoundError: The market is not stored.
        """
        market_id = await self._market_id(MarketRef(source, MarketType.PERPETUAL, symbol))
        async with self._session_factory() as session:
            return await FundingRepository(session).read(market_id, symbol, period)

    async def candle_page(self, page: CandlePageQuery) -> list[Candle]:
        """One page of candles for the chart, in time order; the last one may still be open.

        Raises:
            NotFoundError: No such market.
        """
        async with self._session_factory() as session:
            market = await MarketRepository(session).get_one(page.market_id)
            return await CandleRepository(session).read_page(Symbol.parse(market.symbol), page)

    async def market_funding(self, market_id: int, period: Period) -> list[Funding]:
        """Funding rates of a market in the period, in time order (none for a spot market).

        Raises:
            NotFoundError: No such market.
        """
        async with self._session_factory() as session:
            market = await MarketRepository(session).get_one(market_id)
            return await FundingRepository(session).read(market_id, Symbol.parse(market.symbol), period)

    async def summary(self) -> list[MarketSummary]:
        async with self._session_factory() as session:
            return await MarketRepository(session).summaries()

    async def _market_id(self, market: MarketRef) -> int:
        async with self._session_factory() as session:
            return await MarketRepository(session).get_id(market)


def complete_candles(candles: list[Candle], timeframe: Timeframe, period: Period) -> list[Candle]:
    """Only the candles that end within the period: with end 10:30 the 1h candle 10:00-11:00 is left out."""
    duration = timedelta(seconds=timeframe.seconds)
    return [candle for candle in candles if candle.open_time + duration <= period.end]
