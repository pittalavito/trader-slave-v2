"""What a strategy receives at each cycle and what it answers.

A strategy has no memory of its own: it decides only from the candles it asked for and its open
positions, so a restart or a backtest on the same candles gives the same decisions.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from enum import StrEnum

from app.engine.contract.models import MarketView, Side


class ExpiryAction(StrEnum):
    """What a limit order does when it expires unfilled."""

    CANCEL = "cancel"
    MARKET = "market"  # switch to a market order


@dataclass(frozen=True, slots=True)
class MarketOrder:
    """Filled at once, at the market price."""


@dataclass(frozen=True, slots=True)
class LimitOrder:
    price: Decimal
    valid_for: timedelta
    on_expiry: ExpiryAction


OrderPlan = MarketOrder | LimitOrder


@dataclass(frozen=True, slots=True)
class OpenPosition:
    """An open position of the strategy, as the engine tracks it."""

    position_id: int
    market_id: int
    side: Side
    quantity: Decimal
    entry_price: Decimal
    stop_price: Decimal
    highest_price: Decimal  # since the position opened: what a trailing stop needs
    lowest_price: Decimal
    opened_at: datetime


@dataclass(frozen=True, slots=True)
class CycleInput:
    """Everything a strategy sees in one cycle."""

    now: datetime
    markets: tuple[MarketView, ...]
    positions: tuple[OpenPosition, ...]


@dataclass(frozen=True, slots=True)
class Entry:
    """Open a position. The stop is a price; the size and the leverage are decided by the engine."""

    market_id: int
    side: Side
    stop_price: Decimal
    reason: str
    order: OrderPlan = field(default_factory=MarketOrder)


@dataclass(frozen=True, slots=True)
class Exit:
    position_id: int
    reason: str
    order: OrderPlan = field(default_factory=MarketOrder)


@dataclass(frozen=True, slots=True)
class StopMove:
    """A new stop for an open position. Accepted only if it lowers the risk."""

    position_id: int
    stop_price: Decimal
    reason: str


@dataclass(frozen=True, slots=True)
class Decision:
    """The answer of a strategy for one cycle. Empty means "nothing to do"."""

    entries: tuple[Entry, ...] = ()
    exits: tuple[Exit, ...] = ()
    stop_moves: tuple[StopMove, ...] = ()
