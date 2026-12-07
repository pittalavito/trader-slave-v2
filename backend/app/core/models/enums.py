"""Fixed choices shared by the whole backend. Names end in `Type` or `Status`, except the timeframes (`Timeframe`, `TimeframeBlock`)."""

from enum import StrEnum


class MarketType(StrEnum):
    """Spot: the real coin is bought and sold. Perpetual: futures with leverage, long and short, with funding."""

    SPOT = "spot"
    PERPETUAL = "perpetual"


class RoleType(StrEnum):
    ADMIN = "admin"
    USER = "user"
    OBSERVER = "observer"


class TimeframeBlock(StrEnum):
    """The three timeframe blocks of the functional specification."""

    FAST = "fast"  # 1-3 minutes
    MEDIUM = "medium"  # 5-30 minutes
    SLOW = "slow"  # from 1 hour to 1 day


class Timeframe(StrEnum):
    M1 = "1m"
    M3 = "3m"
    M5 = "5m"
    M15 = "15m"
    M30 = "30m"
    H1 = "1h"
    H4 = "4h"
    D1 = "1d"

    @property
    def seconds(self) -> int:
        unit = {"m": 60, "h": 3600, "d": 86400}[self.value[-1]]
        return int(self.value[:-1]) * unit

    @property
    def block(self) -> TimeframeBlock:
        if self.seconds <= 3 * 60:
            return TimeframeBlock.FAST
        if self.seconds <= 30 * 60:
            return TimeframeBlock.MEDIUM
        return TimeframeBlock.SLOW
