"""What a strategy receives at each cycle and what it answers, and what the layers decide about an entry.

A strategy has no memory of its own: it decides only from the candles it asked for, its open positions
and the last close on each market, so a restart or a backtest on the same candles gives the same decisions.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal

from app.engine.models.enums import CloseReasonType, DirectionType, ExpiryType
from app.engine.models.market import MarketView


@dataclass(frozen=True, slots=True)
class MarketOrder:
    """Filled at once, at the market price."""


@dataclass(frozen=True, slots=True)
class LimitOrder:
    price: Decimal
    valid_for: timedelta
    on_expiry: ExpiryType


OrderPlan = MarketOrder | LimitOrder


@dataclass(frozen=True, slots=True)
class OpenPosition:
    """An open position of the strategy, as the engine tracks it."""

    position_id: int
    market_id: int
    direction: DirectionType
    quantity: Decimal
    entry_price: Decimal
    stop_price: Decimal
    highest_price: Decimal  # since the position opened: what a trailing stop needs
    lowest_price: Decimal
    opened_at: datetime


@dataclass(frozen=True, slots=True)
class LastClose:
    """The last position the strategy closed on one market: what a pause after a stop needs."""

    market_id: int
    direction: DirectionType
    close_reason: CloseReasonType
    closed_at: datetime


@dataclass(frozen=True, slots=True)
class CycleInput:
    """Everything a strategy sees in one cycle."""

    now: datetime
    markets: tuple[MarketView, ...]
    positions: tuple[OpenPosition, ...]
    last_closes: tuple[LastClose, ...] = ()  # one per market where the strategy has closed a position


@dataclass(frozen=True, slots=True)
class Entry:
    """Open a position. The stop is a price; the size and the leverage are decided by the engine."""

    market_id: int
    direction: DirectionType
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


@dataclass(frozen=True, slots=True)
class StrategyState:
    """Capital, open positions and markets with an entry order still waiting, of one strategy inside its run."""

    run_strategy_id: int
    capital: Decimal
    positions: tuple[OpenPosition, ...]
    waiting_entry_markets: tuple[int, ...] = ()
    last_closes: tuple[LastClose, ...] = ()  # one per market where the strategy has closed a position


@dataclass(frozen=True, slots=True)
class Blocked:
    """An entry refused by a layer, with the reason written in the log."""

    reason: str


@dataclass(frozen=True, slots=True)
class SizedEntry:
    """An entry with its size and leverage, ready to be executed."""

    entry: Entry
    quantity: Decimal
    leverage: Decimal
    is_reduced: bool = False  # smaller than the risk per trade asked: capital x leverage was not enough
