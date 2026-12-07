"""What a backtest needs and gives back: the plan of the run, its progress and its result."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.core.models.enums import Timeframe
from app.core.models.value_models import Period, Symbol
from app.engine.execution.simulated.models.book_models import ClosedTrade, EquityPoint, MarketSetup
from app.engine.interfaces import Strategy
from app.engine.models.cycle_models import StrategySetup
from app.engine.models.events import EngineEventRecord
from app.engine.risk.models.risk_models import MarketRules, PortfolioLimits, StrategyLimits


@dataclass(frozen=True, slots=True)
class BacktestMarket:
    symbol: Symbol
    setup: MarketSetup  # fees and slippage (already multiplied for a stress test)
    rules: MarketRules  # quantity step and minimum


@dataclass(frozen=True, slots=True)
class BacktestStrategy:
    setup: StrategySetup
    strategy: Strategy
    timeframe: Timeframe  # the strategy cycle runs at every close of it
    capital: Decimal
    limits: StrategyLimits


@dataclass(frozen=True, slots=True)
class BacktestPlan:
    period: Period
    markets: dict[int, BacktestMarket]
    strategies: tuple[BacktestStrategy, ...]  # in the order they were added: the first takes a free place first
    portfolio: PortfolioLimits


@dataclass(frozen=True, slots=True)
class LoggedEvent:
    run_strategy_id: int
    time: datetime
    event: EngineEventRecord


@dataclass(slots=True)
class BacktestResult:
    events: list[LoggedEvent] = field(default_factory=list)
    trades: list[ClosedTrade] = field(default_factory=list)
    equity: list[EquityPoint] = field(default_factory=list)
    missing_minutes: dict[int, int] = field(default_factory=dict)  # by market
    first_cycles: dict[int, datetime | None] = field(default_factory=dict)  # by strategy: when its warm-up was complete


@dataclass(frozen=True, slots=True)
class BacktestProgress:
    """How far a backtest is, reported once per simulated day, e.g. day 14 of 36."""

    done_days: int
    total_days: int
    label: str  # the day being read, e.g. "2026-03-14"
    closed_trades: int
