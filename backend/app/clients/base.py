"""Shared client interfaces."""

from datetime import datetime
from typing import Protocol

from app.core.types import MarketType, Symbol, Timeframe
from app.engine.contract.models import Candle, Funding, OrderRequest, Position


class MarketDataClient(Protocol):
    """Provides the candles of a market."""

    async def fetch_candles(
        self, symbol: Symbol, timeframe: Timeframe, since: datetime | None = None, limit: int = 500
    ) -> list[Candle]: ...


class HistoricalDataSource(Protocol):
    """A source of past market data for backtests (e.g. the Binance archive).

    Every source returns the same types, so the market module does not care where data comes from.
    Periods are half-open: from `start` included to `end` excluded, in UTC.
    """

    source: str  # stored in markets.source, e.g. "binance"

    async def fetch_candles(self, symbol: Symbol, market_type: MarketType, start: datetime, end: datetime) -> list[Candle]:
        """1-minute candles, ordered by open time."""
        ...

    async def fetch_funding(self, symbol: Symbol, start: datetime, end: datetime) -> list[Funding]:
        """Funding rates of the perpetual market, ordered by time."""
        ...


class TradingClient(Protocol):
    """Opens and closes positions on an account."""

    async def open_position(self, order: OrderRequest) -> Position: ...

    async def close_position(self, position: Position) -> None: ...
