"""Data passed between the engine layers.

Immutable dataclasses (`frozen`, `slots`): fast in backtests and checked by mypy.
External data is validated earlier, at the edges, with Pydantic.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from app.core.types import Symbol, Timeframe


class Side(StrEnum):
    LONG = "long"
    SHORT = "short"


@dataclass(frozen=True, slots=True)
class Candle:
    symbol: Symbol
    open_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    approximated: bool = False  # filled in a gap of the history, not real trades


@dataclass(frozen=True, slots=True)
class Funding:
    """Funding rate of a perpetual market at one settlement time (e.g. 0.0001 = 0.01%)."""

    symbol: Symbol
    time: datetime
    rate: Decimal


@dataclass(frozen=True, slots=True)
class CandleNeed:
    """How many closed candles of one timeframe a strategy needs, e.g. 200 candles of 5m."""

    timeframe: Timeframe
    count: int


@dataclass(frozen=True, slots=True)
class MarketView:
    """The closed candles of one market a strategy asked for, by timeframe, oldest first."""

    market_id: int
    symbol: Symbol
    candles: dict[Timeframe, tuple[Candle, ...]]
    last_price: Decimal  # close of the last closed 1-minute candle


# Position and OrderRequest are what the trading clients use today; they are replaced by the
# engine orders when the real clients are connected to the engine (simulated execution: app.engine.execution.simulated).


@dataclass(frozen=True, slots=True)
class Position:
    symbol: Symbol
    side: Side
    quantity: Decimal
    entry_price: Decimal
    leverage: int
    opened_at: datetime


@dataclass(frozen=True, slots=True)
class OrderRequest:
    symbol: Symbol
    side: Side
    quantity: Decimal
    leverage: int
