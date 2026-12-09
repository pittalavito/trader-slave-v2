"""Simulated client for tests: candles loaded by hand, shown only once closed by the clock.

Simulated orders live in the engine (app.engine.execution.simulated).
"""

from collections import defaultdict
from datetime import datetime, timedelta

from app.core.clock import Clock
from app.core.models.enums import Timeframe
from app.core.models.value_models import Symbol
from app.engine.models.market import Candle


class SimulatedClient:
    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._candles: dict[tuple[Symbol, Timeframe], list[Candle]] = defaultdict(list)

    def load_candles(self, timeframe: Timeframe, candles: list[Candle]) -> None:
        for candle in candles:
            self._candles[(candle.symbol, timeframe)].append(candle)

    async def fetch_candles(self, symbol: Symbol, timeframe: Timeframe, since: datetime | None = None, limit: int = 500) -> list[Candle]:
        # Only candles already closed according to the clock: at 10:00 the last one is 9:59-10:00.
        now = self._clock.now()
        visible_candles = [candle for candle in self._candles[(symbol, timeframe)] if _is_visible(candle, timeframe, now, since)]
        return visible_candles[-limit:]


def _is_visible(candle: Candle, timeframe: Timeframe, now: datetime, since: datetime | None) -> bool:
    return _close_time(candle, timeframe) <= now and (since is None or candle.open_time >= since)


def _close_time(candle: Candle, timeframe: Timeframe) -> datetime:
    return candle.open_time + timedelta(seconds=timeframe.seconds)
