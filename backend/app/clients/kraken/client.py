"""Kraken Futures through ccxt.

For now only candle reads, needed from the "Market data" phase.
Orders arrive in the "Real money: strategy B on Kraken" phase.
"""

from datetime import datetime

import ccxt.async_support as ccxt

from app.clients.exchange import parse_candles
from app.clients.interfaces import OhlcvExchange
from app.core.errors import ExternalServiceError
from app.core.models.enums import Timeframe
from app.core.models.value_models import Symbol
from app.core.observability import observed
from app.engine.models.market import Candle


class KrakenFuturesClient:
    def __init__(self, exchange: OhlcvExchange | None = None) -> None:
        # The exchange can be injected (a fake one in tests).
        self._exchange: OhlcvExchange = exchange or ccxt.krakenfutures({"enableRateLimit": True})

    @staticmethod
    def market_symbol(symbol: Symbol) -> str:
        """ccxt symbol of the linear perpetual, e.g. BTC/USD:USD."""
        return f"{symbol.base}/{symbol.quote}:{symbol.quote}"

    @observed(name="kraken.fetch_candles", fields=["symbol", "timeframe"])
    async def fetch_candles(self, symbol: Symbol, timeframe: Timeframe, since: datetime | None = None, limit: int = 500) -> list[Candle]:
        since_ms = int(since.timestamp() * 1000) if since else None
        try:
            rows = await self._exchange.fetch_ohlcv(self.market_symbol(symbol), timeframe.value, since=since_ms, limit=limit)
        except ccxt.BaseError as exc:
            raise ExternalServiceError("Kraken did not return the candles", code="kraken_error", details={"reason": str(exc)}) from exc
        return [row.to_candle(symbol) for row in parse_candles(rows, "kraken")]

    async def close(self) -> None:
        await self._exchange.close()
