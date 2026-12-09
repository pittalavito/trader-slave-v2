"""What the simulated book keeps in memory: open positions, waiting orders, closed trades, equity.

They map one to one on the tables `engine_positions` and `engine_orders`, where the backtest runner
saves them (part 5 of the engine).
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.engine.models.decisions import LimitOrder, OpenPosition, OrderPlan, SizedEntry
from app.engine.models.enums import CloseReasonType, DirectionType, OrderPurposeType


@dataclass(frozen=True, slots=True)
class MarketSetup:
    """What the book needs to know about one market."""

    is_perpetual: bool
    maker_fee: Decimal
    taker_fee: Decimal
    slippage: Decimal


@dataclass
class SimPosition:
    position_id: int
    run_strategy_id: int
    market_id: int
    direction: DirectionType
    quantity: Decimal
    entry_price: Decimal
    leverage: Decimal
    margin: Decimal
    liquidation_price: Decimal | None  # None on spot
    stop_price: Decimal
    entry_reason: str
    opened_at: datetime
    highest_price: Decimal
    lowest_price: Decimal
    fees: Decimal = Decimal(0)
    funding: Decimal = Decimal(0)
    slippage: Decimal = Decimal(0)

    def view(self) -> OpenPosition:
        return OpenPosition(
            position_id=self.position_id,
            market_id=self.market_id,
            direction=self.direction,
            quantity=self.quantity,
            entry_price=self.entry_price,
            stop_price=self.stop_price,
            highest_price=self.highest_price,
            lowest_price=self.lowest_price,
            opened_at=self.opened_at,
        )


@dataclass
class SimOrder:
    """A waiting order. Entries carry their sized entry, exits the position they close."""

    order_id: int
    run_strategy_id: int
    market_id: int
    purpose: OrderPurposeType
    is_buy: bool
    plan: OrderPlan
    placed_at: datetime
    reason: str
    sized: SizedEntry | None = None
    position_id: int | None = None

    @property
    def limit(self) -> LimitOrder | None:
        return self.plan if isinstance(self.plan, LimitOrder) else None

    @property
    def expires_at(self) -> datetime | None:
        return self.placed_at + self.limit.valid_for if self.limit else None


@dataclass(frozen=True, slots=True)
class ClosedTrade:
    position: SimPosition
    exit_price: Decimal
    closed_at: datetime
    close_reason: CloseReasonType
    net_pnl: Decimal
    is_ambiguous_minute: bool = False  # stop and profit exit both possible in the same minute: stop assumed


@dataclass
class StrategyAccount:
    """Free cash of one strategy. Margins of open positions are out of it while they are open."""

    cash: Decimal
    closed: list[ClosedTrade] = field(default_factory=list)
    last_by_market: dict[int, ClosedTrade] = field(default_factory=dict)  # newest closed trade of each market


@dataclass(frozen=True, slots=True)
class EquityPoint:
    """Equity of one strategy (or of all of them when `run_strategy_id` is None) at one time."""

    run_strategy_id: int | None
    time: datetime
    equity: Decimal  # cash + margins + unrealized result
    cash: Decimal
    unrealized_pnl: Decimal
    open_positions: int


@dataclass(frozen=True, slots=True)
class Fill:
    """Where an order was filled: price after slippage, fee rate, slippage per unit and time."""

    price: Decimal
    fee_rate: Decimal
    slippage_per_unit: Decimal
    time: datetime
