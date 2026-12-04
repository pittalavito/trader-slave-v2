"""Simulated client for backtests, paper trading and tests.

Fills orders at the close of the last closed candle, without touching any
account. Fees and slippage arrive in the "Backtest engine" phase.
"""

from collections import defaultdict
from datetime import datetime, timedelta

from app.core.clock import Clock
from app.core.errors import DomainError
from app.core.types import Symbol, Timeframe
from app.engine.contract.models import Candle, OrderRequest, Position


class SimulatedClient:
    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._candles: dict[tuple[Symbol, Timeframe], list[Candle]] = defaultdict(list)
        self.open_positions: list[Position] = []

    def load_candles(self, timeframe: Timeframe, candles: list[Candle]) -> None:
        for candle in candles:
            self._candles[(candle.symbol, timeframe)].append(candle)

    async def fetch_candles(self, symbol: Symbol, timeframe: Timeframe, since: datetime | None = None, limit: int = 500) -> list[Candle]:
        # Only candles already closed according to the clock: at 10:00 the last one is 9:59-10:00.
        now = self._clock.now()
        visible_candles = [candle for candle in self._candles[(symbol, timeframe)] if _is_visible(candle, timeframe, now, since)]
        return visible_candles[-limit:]

    def _last_price(self, symbol: Symbol) -> Candle:
        """The closed candle that ended last, whatever its timeframe: its close is the latest known price."""
        now = self._clock.now()
        latest: tuple[datetime, Candle] | None = None
        for (candle_symbol, timeframe), candles in self._candles.items():
            if candle_symbol != symbol:
                continue
            for candle in candles:
                close_time = _close_time(candle, timeframe)
                if close_time <= now and (latest is None or close_time > latest[0]):
                    latest = (close_time, candle)
        if latest is None:
            raise DomainError("No price available for the symbol", details={"symbol": str(symbol)})
        return latest[1]

    async def open_position(self, order: OrderRequest) -> Position:
        price = self._last_price(order.symbol).close
        position = Position(order.symbol, order.side, order.quantity, price, order.leverage, self._clock.now())
        self.open_positions.append(position)
        return position

    async def close_position(self, position: Position) -> None:
        self.open_positions.remove(position)


def _is_visible(candle: Candle, timeframe: Timeframe, now: datetime, since: datetime | None) -> bool:
    return _close_time(candle, timeframe) <= now and (since is None or candle.open_time >= since)


def _close_time(candle: Candle, timeframe: Timeframe) -> datetime:
    return candle.open_time + timedelta(seconds=timeframe.seconds)
