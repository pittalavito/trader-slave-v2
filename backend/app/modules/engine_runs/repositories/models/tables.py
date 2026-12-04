"""Tables of the engine runs: one backtest, simulation or real-money period, with its own capital and strategies;
orders, positions, events and equity snapshots point back to it, and deleting a run deletes all of them.
Trading times (`placed_at`, `opened_at`, `time`...) are engine clock times (simulated in a backtest);
`created_at` is always the real time the row was written.
"""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TypedDict

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, Numeric, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.types import MarketType, Timeframe
from app.db.base import Base, TimestampMixin
from app.engine.contract.events import EventKind

# Shapes of the JSON columns. Decimal values are written as text, so the exact value survives the round trip.

StrategyParams = dict[str, str]  # parameters of one strategy, e.g. {"stop_loss": "0.02"}; each strategy validates its own
EventDetails = dict[str, str]  # numbers of one event as text, e.g. {"price": "91230.5"}; shapes per kind come with the engine


class QuantityRule(TypedDict):  # quantities the exchange accepts for one coin: multiples of `step`, at least `minimum`
    step: str
    minimum: str


class CostSnapshot(TypedDict):
    """Copy of a cost profile taken when the run starts: later edits of the profile do not change old runs."""

    profile_name: str
    market_type: str
    maker_fee: str
    taker_fee: str
    default_slippage: str
    slippages: dict[str, str]  # by coin, e.g. {"BTC": "0.0003"}
    quantity_rules: dict[str, QuantityRule]  # by coin, e.g. {"SOL": {"step": "0.01", "minimum": "0.1"}}


class RunSettings(TypedDict):
    """Run-wide settings: the slippage multiplier (2 = stress test), the leverage cap and the portfolio brakes (None = no brake)."""

    slippage_multiplier: str
    leverage_cap: str
    daily_loss_limit: str | None
    max_open_positions: int | None


class RunDataNotes(TypedDict, total=False):
    """What the report must say about the data of a backtest. Keys are ids as text (JSON keys)."""

    missing_minutes: dict[str, int]  # by market: minutes with no candle in the period
    first_cycles: dict[str, str | None]  # by run strategy: first cycle after the warm-up (ISO time), None = never


class RunKind(StrEnum):
    BACKTEST = "backtest"
    SIMULATION = "simulation"
    LIVE = "live"  # real money


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    FINISHED = "finished"
    FAILED = "failed"
    STOPPED = "stopped"


class RunStrategyStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"


class OrderPurpose(StrEnum):
    ENTRY = "entry"
    EXIT = "exit"
    STOP = "stop"


class OrderSide(StrEnum):
    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


class OnExpiry(StrEnum):
    """What a limit order does when it expires unfilled."""

    CANCEL = "cancel"
    MARKET = "market"  # switch to a market order


class OrderStatus(StrEnum):
    PENDING = "pending"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REJECTED = "rejected"


class PositionSide(StrEnum):
    LONG = "long"
    SHORT = "short"


class PositionStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    LIQUIDATED = "liquidated"


class CloseReason(StrEnum):
    SIGNAL = "signal"
    STOP = "stop"
    LIQUIDATION = "liquidation"
    EMERGENCY = "emergency"
    END_OF_RUN = "end_of_run"  # still open when a backtest ends: closed at the last price


def _enum[EnumT: StrEnum](enum: type[EnumT], name: str) -> Enum:
    return Enum(enum, name=name, values_callable=lambda members: [member.value for member in members])


def _run_fk() -> ForeignKey:
    return ForeignKey("engine_runs.id", ondelete="CASCADE")


def _run_strategy_fk() -> ForeignKey:
    return ForeignKey("engine_run_strategies.id", ondelete="CASCADE")


class CostProfile(TimestampMixin, Base):
    """Fees and slippage of one exchange and market type, e.g. "Kraken perpetual". Funding is read elsewhere."""

    __tablename__ = "cost_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    market_type: Mapped[MarketType] = mapped_column(_enum(MarketType, "market_type"))
    maker_fee: Mapped[Decimal] = mapped_column(Numeric)
    taker_fee: Mapped[Decimal] = mapped_column(Numeric)
    default_slippage: Mapped[Decimal] = mapped_column(Numeric)
    slippages: Mapped[dict[str, str]] = mapped_column(JSONB, default=dict, server_default="{}")
    quantity_rules: Mapped[dict[str, QuantityRule]] = mapped_column(JSONB, default=dict, server_default="{}")
    note: Mapped[str | None] = mapped_column(String(2000))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class EngineRun(TimestampMixin, Base):
    __tablename__ = "engine_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[RunKind] = mapped_column(_enum(RunKind, "run_kind"))
    status: Mapped[RunStatus] = mapped_column(_enum(RunStatus, "run_status"), default=RunStatus.QUEUED, server_default="queued")
    portfolio_id: Mapped[int | None] = mapped_column(Integer)  # the real portfolio; None in backtests. FK when portfolios exist
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(200))
    starting_capital: Mapped[Decimal] = mapped_column(Numeric)
    currency: Mapped[str] = mapped_column(String(10))
    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # backtest only
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # real time
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    code_version: Mapped[str] = mapped_column(String(64))  # the commit the run used
    error: Mapped[str | None] = mapped_column(String(1000))  # why the run failed or was stopped
    data_notes: Mapped[RunDataNotes] = mapped_column(JSONB, default=dict, server_default="{}")
    settings: Mapped[RunSettings] = mapped_column(JSONB)


class EngineRunStrategy(Base):
    """One strategy inside a run, with its capital share, limits and the copy of its cost profile."""

    __tablename__ = "engine_run_strategies"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(_run_fk(), index=True)
    strategy: Mapped[str] = mapped_column(String(100))  # name in the code, e.g. "pattern"
    timeframe: Mapped[Timeframe] = mapped_column(_enum(Timeframe, "timeframe"))
    capital_share: Mapped[Decimal] = mapped_column(Numeric)  # fraction of the run capital, e.g. 0.6
    params: Mapped[StrategyParams] = mapped_column(JSONB, default=dict, server_default="{}")
    risk_per_trade: Mapped[Decimal] = mapped_column(Numeric)  # loss if the stop hits, as a fraction of the strategy capital
    leverage: Mapped[Decimal] = mapped_column(Numeric)  # fixed for the strategy, under the app cap; spot is always 1x
    daily_loss_limit: Mapped[Decimal | None] = mapped_column(Numeric)  # None = no daily brake
    costs: Mapped[CostSnapshot] = mapped_column(JSONB)
    status: Mapped[RunStrategyStatus] = mapped_column(
        _enum(RunStrategyStatus, "run_strategy_status"), default=RunStrategyStatus.ACTIVE, server_default="active"
    )


class EngineRunStrategyMarket(Base):
    __tablename__ = "engine_run_strategy_markets"

    run_strategy_id: Mapped[int] = mapped_column(_run_strategy_fk(), primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), primary_key=True)


class EngineOrder(TimestampMixin, Base):
    __tablename__ = "engine_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(_run_fk(), index=True)
    run_strategy_id: Mapped[int] = mapped_column(_run_strategy_fk(), index=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"))
    position_id: Mapped[int | None] = mapped_column(ForeignKey("engine_positions.id", ondelete="CASCADE"), index=True)
    purpose: Mapped[OrderPurpose] = mapped_column(_enum(OrderPurpose, "order_purpose"))
    side: Mapped[OrderSide] = mapped_column(_enum(OrderSide, "order_side"))
    order_type: Mapped[OrderType] = mapped_column(_enum(OrderType, "order_type"))
    quantity: Mapped[Decimal] = mapped_column(Numeric)
    limit_price: Mapped[Decimal | None] = mapped_column(Numeric)
    stop_price: Mapped[Decimal | None] = mapped_column(Numeric)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    on_expiry: Mapped[OnExpiry | None] = mapped_column(_enum(OnExpiry, "order_on_expiry"))
    status: Mapped[OrderStatus] = mapped_column(_enum(OrderStatus, "order_status"), default=OrderStatus.PENDING, server_default="pending")
    filled_quantity: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(0), server_default="0")
    average_price: Mapped[Decimal | None] = mapped_column(Numeric)
    fee: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(0), server_default="0")
    slippage: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(0), server_default="0")
    exchange_order_id: Mapped[str | None] = mapped_column(String(100))
    placed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # filled, cancelled, expired or rejected


class EnginePosition(TimestampMixin, Base):
    __tablename__ = "engine_positions"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(_run_fk(), index=True)
    run_strategy_id: Mapped[int] = mapped_column(_run_strategy_fk(), index=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"))
    side: Mapped[PositionSide] = mapped_column(_enum(PositionSide, "position_side"))
    status: Mapped[PositionStatus] = mapped_column(
        _enum(PositionStatus, "position_status"), default=PositionStatus.OPEN, server_default="open"
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric)
    entry_price: Mapped[Decimal] = mapped_column(Numeric)
    exit_price: Mapped[Decimal | None] = mapped_column(Numeric)
    leverage: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(1), server_default="1")
    margin: Mapped[Decimal] = mapped_column(Numeric)  # isolated margin put on the position
    liquidation_price: Mapped[Decimal | None] = mapped_column(Numeric)  # None on spot
    stop_price: Mapped[Decimal] = mapped_column(Numeric)  # the current stop
    highest_price: Mapped[Decimal] = mapped_column(Numeric)  # since the position opened (trailing stops)
    lowest_price: Mapped[Decimal] = mapped_column(Numeric)
    entry_reason: Mapped[str] = mapped_column(String(500))
    close_reason: Mapped[CloseReason | None] = mapped_column(_enum(CloseReason, "position_close_reason"))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fees: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(0), server_default="0")
    funding: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(0), server_default="0")  # paid (+) or received (-)
    slippage: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(0), server_default="0")
    net_pnl: Mapped[Decimal | None] = mapped_column(Numeric)  # set when closed
    max_unrealized_gain: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(0), server_default="0")
    max_unrealized_loss: Mapped[Decimal] = mapped_column(Numeric, default=Decimal(0), server_default="0")


class EngineEvent(TimestampMixin, Base):
    """A fact of the run log. Empty cycles are not written."""

    __tablename__ = "engine_events"
    __table_args__ = (Index("ix_engine_events_run_id_time", "run_id", "time"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(_run_fk())
    run_strategy_id: Mapped[int | None] = mapped_column(_run_strategy_fk())  # None = a portfolio fact
    market_id: Mapped[int | None] = mapped_column(ForeignKey("markets.id"))
    position_id: Mapped[int | None] = mapped_column(ForeignKey("engine_positions.id", ondelete="CASCADE"))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("engine_orders.id", ondelete="CASCADE"))
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    kind: Mapped[EventKind] = mapped_column(_enum(EventKind, "engine_event_kind"))
    reason: Mapped[str] = mapped_column(String(500))
    details: Mapped[EventDetails] = mapped_column(JSONB, default=dict, server_default="{}")


class EngineEquitySnapshot(Base):
    """Equity of one strategy (or of the whole run when `run_strategy_id` is None) at one time."""

    __tablename__ = "engine_equity_snapshots"
    __table_args__ = (Index("ix_engine_equity_snapshots_run_strategy_time", "run_id", "run_strategy_id", "time"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(_run_fk())
    run_strategy_id: Mapped[int | None] = mapped_column(_run_strategy_fk())
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    equity: Mapped[Decimal] = mapped_column(Numeric)  # cash + unrealized pnl
    cash: Mapped[Decimal] = mapped_column(Numeric)
    unrealized_pnl: Mapped[Decimal] = mapped_column(Numeric)
    open_positions: Mapped[int] = mapped_column(Integer)
