"""What a backtest needs: the plan of the run, where its candles come from, and what it gives back."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.core.types import Period, Symbol, Timeframe
from app.engine.contract.events import EngineEventRecord
from app.engine.contract.layers import EventLog, Strategy
from app.engine.contract.models import Candle, Funding
from app.engine.cycle import StrategySetup
from app.engine.execution.simulated.records import ClosedTrade, EquityPoint, MarketSetup
from app.engine.risk.limits import MarketRules, PortfolioLimits, StrategyLimits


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


class CandleHistory(ABC):
    """Stored candles and funding rates (the database in the app, lists in tests)."""

    @abstractmethod
    async def minutes(self, market_id: int, period: Period) -> list[Candle]:
        """1-minute candles of the period, in time order."""

    @abstractmethod
    async def warmup(self, market_id: int, timeframe: Timeframe, before: datetime, count: int) -> list[Candle]:
        """Up to `count` candles of the timeframe closed before `before`, oldest first."""

    @abstractmethod
    async def funding(self, market_id: int, period: Period) -> list[Funding]: ...


@dataclass(frozen=True, slots=True)
class LoggedEvent:
    run_strategy_id: int
    time: datetime
    event: EngineEventRecord


class MemoryLog(EventLog):
    """Keeps the events in memory: they are saved only when the backtest ends well."""

    def __init__(self) -> None:
        self.events: list[LoggedEvent] = []

    async def record(self, run_strategy_id: int, time: datetime, event: EngineEventRecord) -> None:
        self.events.append(LoggedEvent(run_strategy_id, time, event))


@dataclass(slots=True)
class BacktestResult:
    events: list[LoggedEvent] = field(default_factory=list)
    trades: list[ClosedTrade] = field(default_factory=list)
    equity: list[EquityPoint] = field(default_factory=list)
    missing_minutes: dict[int, int] = field(default_factory=dict)  # by market
    first_cycles: dict[int, datetime | None] = field(default_factory=dict)  # by strategy: when its warm-up was complete
