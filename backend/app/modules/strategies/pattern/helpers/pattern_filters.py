"""The two filters in front of an entry: a pause on a market after a stop, and the trend of the last hours."""

from datetime import datetime, timedelta
from decimal import Decimal

from app.engine.models.decisions import LastClose
from app.engine.models.enums import CloseReasonType, DirectionType
from app.engine.models.market import Candle


def is_paused(last_close: LastClose | None, now: datetime, pause: timedelta) -> bool:
    """True while the last position on the market closed at its stop less than `pause` ago (a zero pause never pauses)."""
    if last_close is None or last_close.close_reason is not CloseReasonType.STOP:
        return False
    return now - last_close.closed_at < pause


def is_with_trend(direction: DirectionType, hourly: tuple[Candle, ...], hours: int) -> bool:
    """Long only above the average close of the last `hours` hourly candles, short only below; 0 hours = no filter.

    Without enough hourly candles yet the entry waits: the filter never guesses the trend.
    """
    if hours == 0:
        return True
    if len(hourly) < hours:
        return False
    closes = [candle.close for candle in hourly[-hours:]]
    average = sum(closes, Decimal(0)) / hours
    last = closes[-1]
    return last > average if direction is DirectionType.LONG else last < average
