"""Stored candles and funding for the backtest runner, read from the market tables."""

from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models.enums import Timeframe
from app.core.models.value_models import Period, Symbol
from app.engine.models.market import Candle, Funding
from app.engine.modes.backtest.interfaces import CandleHistory
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.funding_repository import FundingRepository
from app.modules.market.repositories.models.query_params import CandlePageQuery


class DatabaseHistory(CandleHistory):
    def __init__(self, session: AsyncSession, symbols: dict[int, Symbol]) -> None:
        self._candles = CandleRepository(session)
        self._funding = FundingRepository(session)
        self._symbols = symbols

    async def minutes(self, market_id: int, period: Period) -> list[Candle]:
        return await self._candles.read(market_id, self._symbols[market_id], Timeframe.M1, period)

    async def warmup(self, market_id: int, timeframe: Timeframe, before: datetime, count: int) -> list[Candle]:
        page = CandlePageQuery(market_id, timeframe, before=before, limit=count + 1)
        candles = await self._candles.read_page(self._symbols[market_id], page)
        length = timedelta(seconds=timeframe.seconds)
        return [candle for candle in candles if candle.open_time + length <= before][-count:]  # only closed candles

    async def funding(self, market_id: int, period: Period) -> list[Funding]:
        return await self._funding.read(market_id, self._symbols[market_id], period)
