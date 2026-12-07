"""Shared client interfaces."""

from datetime import datetime
from typing import Any, Protocol

from app.core.models.enums import MarketType, Timeframe
from app.core.models.value_models import Symbol
from app.engine.models.market import Candle, Funding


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


class OhlcvExchange(Protocol):
    """An exchange that serves candles."""

    async def fetch_ohlcv(self, symbol: str, timeframe: str, since: int | None = None, limit: int | None = None) -> Any: ...

    async def close(self) -> None: ...


class FundingExchange(OhlcvExchange, Protocol):
    """An exchange of perpetuals: candles and funding rates."""

    async def fetch_funding_rate_history(self, symbol: str, since: int | None = None, limit: int | None = None) -> Any: ...
