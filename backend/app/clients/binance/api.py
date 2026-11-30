"""Binance API through ccxt, for the recent days that are not in the monthly archive yet.

Slower than the archive (1000 candles per call), so it covers only the tail of the history.
"""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import ccxt.async_support as ccxt

from app.core.errors import ExternalServiceError
from app.core.observability import observed
from app.core.types import MarketType, Symbol
from app.engine.models import Candle, Funding

PAGE = 1000  # most rows Binance returns per call
ONE_MINUTE_MS = 60_000


class BinanceApi:
    source = "binance"

    def __init__(self, spot: Any | None = None, perpetual: Any | None = None) -> None:
        # The exchanges can be injected (fake ones in tests).
        self._exchanges = {
            MarketType.SPOT: spot or ccxt.binance({"enableRateLimit": True}),
            MarketType.PERPETUAL: perpetual or ccxt.binanceusdm({"enableRateLimit": True}),
        }

    @observed(name="binance_api.fetch_candles", fields=["symbol", "market_type", "start", "end"])
    async def fetch_candles(self, symbol: Symbol, market_type: MarketType, start: datetime, end: datetime) -> list[Candle]:
        exchange = self._exchanges[market_type]
        candles: list[Candle] = []
        since, end_ms = _ms(start), _ms(end)
        while since < end_ms:
            page = await _call(exchange.fetch_ohlcv(_ccxt_symbol(symbol, market_type), "1m", since=since, limit=PAGE))
            rows = [row for row in page if since <= row[0] < end_ms]
            candles += [_to_candle(symbol, row) for row in rows]
            if not rows or len(page) < PAGE:  # a short page is the last one
                break
            since = rows[-1][0] + ONE_MINUTE_MS
        return candles

    @observed(name="binance_api.fetch_funding", fields=["symbol", "start", "end"])
    async def fetch_funding(self, symbol: Symbol, start: datetime, end: datetime) -> list[Funding]:
        exchange = self._exchanges[MarketType.PERPETUAL]
        funding: list[Funding] = []
        since, end_ms = _ms(start), _ms(end)
        while since < end_ms:
            page = await _call(exchange.fetch_funding_rate_history(_ccxt_symbol(symbol, MarketType.PERPETUAL), since=since, limit=PAGE))
            entries = [entry for entry in page if since <= entry["timestamp"] < end_ms]
            funding += [Funding(symbol, _time(entry["timestamp"]), Decimal(str(entry["fundingRate"]))) for entry in entries]
            if not entries or len(page) < PAGE:
                break
            since = entries[-1]["timestamp"] + 1
        return funding

    async def close(self) -> None:
        for exchange in self._exchanges.values():
            await exchange.close()


async def _call(request: Any) -> Any:
    try:
        return await request
    except ccxt.BaseError as exc:
        raise ExternalServiceError("Binance did not return the data", code="binance_error", details={"reason": str(exc)}) from exc


def _to_candle(symbol: Symbol, row: list[Any]) -> Candle:
    timestamp_ms, open_price, high, low, close, volume = row[:6]
    # str() before Decimal: avoids carrying float rounding errors over.
    return Candle(
        symbol,
        _time(timestamp_ms),
        open=Decimal(str(open_price)),
        high=Decimal(str(high)),
        low=Decimal(str(low)),
        close=Decimal(str(close)),
        volume=Decimal(str(volume or 0)),
    )


def _ccxt_symbol(symbol: Symbol, market_type: MarketType) -> str:
    return str(symbol) if market_type is MarketType.SPOT else f"{symbol}:{symbol.quote}"


def _ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)


def _time(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, tz=UTC)
