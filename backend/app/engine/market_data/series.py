"""Candles of longer timeframes built in memory from 1-minute candles, as the database aggregates do.

Buckets start at multiples of the timeframe from midnight UTC (e.g. 4h: 00:00, 04:00...). A bucket closes
when its last minute arrives, or when time passes its end even if minutes are missing.
"""

from collections import deque
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from app.core.models.enums import Timeframe
from app.engine.models.market import Candle

MINUTE = timedelta(minutes=1)


def bucket_start(moment: datetime, timeframe: Timeframe) -> datetime:
    seconds = int(moment.timestamp())
    return datetime.fromtimestamp(seconds - seconds % timeframe.seconds, tz=UTC)


def is_bucket_close(moment: datetime, timeframe: Timeframe) -> bool:
    """`moment` is the close time of a candle of the timeframe."""
    return int(moment.timestamp()) % timeframe.seconds == 0


class CandleSeries:
    """The last `keep` closed candles of one market and timeframe, oldest first."""

    def __init__(self, timeframe: Timeframe, keep: int, warmup: list[Candle]) -> None:
        self._timeframe = timeframe
        self._closed: deque[Candle] = deque(warmup[-keep:], maxlen=keep)
        self._building: Candle | None = None

    def closed(self, count: int) -> tuple[Candle, ...]:
        return tuple(self._closed)[-count:]

    def add_minute(self, minute: Candle) -> None:
        start = bucket_start(minute.open_time, self._timeframe)
        if self._building is not None and self._building.open_time != start:
            self._close()
        self._building = _merge(self._building, minute, start)
        self.close_until(minute.open_time + MINUTE)

    def close_until(self, now: datetime) -> None:
        """Closes the bucket being built if `now` is at or after its end."""
        if self._building is not None and now >= self._building.open_time + timedelta(seconds=self._timeframe.seconds):
            self._close()

    def _close(self) -> None:
        if self._building is not None:
            self._closed.append(self._building)
        self._building = None


def _merge(building: Candle | None, minute: Candle, start: datetime) -> Candle:
    if building is None:
        return replace(minute, open_time=start)
    return replace(
        building,
        high=max(building.high, minute.high),
        low=min(building.low, minute.low),
        close=minute.close,
        volume=building.volume + minute.volume,
        approximated=building.approximated or minute.approximated,
    )
