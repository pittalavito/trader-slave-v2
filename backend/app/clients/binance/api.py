"""Binance API through ccxt, for the recent days that are not in the monthly archive yet.

Slower than the archive (1000 candles per call), so it covers only the tail of the history.
"""

from collections.abc import Awaitable
from datetime import datetime
from typing import Any

import ccxt.async_support as ccxt

from app.clients.exchange import parse_candles, parse_funding
from app.clients.interfaces import FundingExchange, OhlcvExchange
from app.core.errors import ExternalServiceError
from app.core.models.enums import MarketType
from app.core.models.value_models import Symbol
from app.core.observability import observed
from app.engine.models.market import Candle, Funding

PAGE = 1000  # most rows Binance returns per call
ONE_MINUTE_MS = 60_000


class BinanceApi:
    source = "binance"

    def __init__(self, spot: OhlcvExchange | None = None, perpetual: FundingExchange | None = None) -> None:
        # The exchanges can be injected (fake ones in tests).
        self._spot: OhlcvExchange = spot or ccxt.binance({"enableRateLimit": True})
        self._perpetual: FundingExchange = perpetual or ccxt.binanceusdm({"enableRateLimit": True})

    @observed(name="binance_api.fetch_candles", fields=["symbol", "market_type", "start", "end"])
    async def fetch_candles(self, symbol: Symbol, market_type: MarketType, start: datetime, end: datetime) -> list[Candle]:
        exchange = self._spot if market_type is MarketType.SPOT else self._perpetual
        candles: list[Candle] = []
        since, end_ms = _ms(start), _ms(end)
        while since < end_ms:
            response = await _call(exchange.fetch_ohlcv(_ccxt_symbol(symbol, market_type), "1m", since=since, limit=PAGE))
            page = parse_candles(response, self.source)
            rows = [row for row in page if since <= row.timestamp < end_ms]
            candles += [row.to_candle(symbol) for row in rows]
            if not rows or len(page) < PAGE:  # a short page is the last one
                break
            since = rows[-1].timestamp + ONE_MINUTE_MS
        return candles

    @observed(name="binance_api.fetch_funding", fields=["symbol", "start", "end"])
    async def fetch_funding(self, symbol: Symbol, start: datetime, end: datetime) -> list[Funding]:
        ccxt_symbol = _ccxt_symbol(symbol, MarketType.PERPETUAL)
        funding: list[Funding] = []
        since, end_ms = _ms(start), _ms(end)
        while since < end_ms:
            response = await _call(self._perpetual.fetch_funding_rate_history(ccxt_symbol, since=since, limit=PAGE))
            page = parse_funding(response, self.source)
            entries = [entry for entry in page if since <= entry.timestamp < end_ms]
            funding += [entry.to_funding(symbol) for entry in entries]
            if not entries or len(page) < PAGE:
                break
            since = entries[-1].timestamp + 1
        return funding

    async def close(self) -> None:
        await self._spot.close()
        await self._perpetual.close()


async def _call(request: Awaitable[Any]) -> Any:
    try:
        return await request
    except ccxt.BaseError as exc:
        raise ExternalServiceError("Binance did not return the data", code="binance_error", details={"reason": str(exc)}) from exc


def _ccxt_symbol(symbol: Symbol, market_type: MarketType) -> str:
    return str(symbol) if market_type is MarketType.SPOT else f"{symbol}:{symbol.quote}"


def _ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)
