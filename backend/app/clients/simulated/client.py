"""Simulated client for backtests, paper trading and tests.

Fills orders at the price of the last known candle, without touching any
account. Fees and slippage arrive in the "Backtest engine" phase.
"""

from collections import defaultdict
from datetime import datetime

from app.core.clock import Clock
from app.core.errors import DomainError
from app.core.types import Symbol, Timeframe
from app.engine.models import Candle, OrderRequest, Position


class SimulatedClient:
    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._candles: dict[tuple[Symbol, Timeframe], list[Candle]] = defaultdict(list)
        self.open_positions: list[Position] = []

    def load_candles(self, timeframe: Timeframe, candles: list[Candle]) -> None:
        for candle in candles:
            self._candles[(candle.symbol, timeframe)].append(candle)

    async def fetch_candles(self, symbol: Symbol, timeframe: Timeframe, since: datetime | None = None, limit: int = 500) -> list[Candle]:
        # Only candles that already "happened" according to the clock: no peeking into the future.
        now = self._clock.now()
        visible_candles = [candle for candle in self._candles[(symbol, timeframe)] if _is_visible(candle, now, since)]
        return visible_candles[-limit:]

    def _last_price(self, symbol: Symbol) -> Candle:
        now = self._clock.now()
        candidates: list[Candle] = []
        for (candle_symbol, _), candles in self._candles.items():
            if candle_symbol == symbol:
                candidates.extend(candle for candle in candles if candle.open_time <= now)
        if not candidates:
            raise DomainError("No price available for the symbol", details={"symbol": str(symbol)})
        return max(candidates, key=lambda candle: candle.open_time)

    async def open_position(self, order: OrderRequest) -> Position:
        price = self._last_price(order.symbol).close
        position = Position(order.symbol, order.side, order.quantity, price, order.leverage, self._clock.now())
        self.open_positions.append(position)
        return position

    async def close_position(self, position: Position) -> None:
        self.open_positions.remove(position)


def _is_visible(candle: Candle, now: datetime, since: datetime | None) -> bool:
    return candle.open_time <= now and (since is None or candle.open_time >= since)
