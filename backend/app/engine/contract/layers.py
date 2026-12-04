"""The engine layers, taken from the old trader-slave.

Each strategy only implements `Strategy` (the signal layer). Market data, risk, sizing, execution and
portfolio are shared by all strategies; backtest, simulation and real money only swap the implementations.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.engine.contract.decisions import CycleInput, Decision, Entry, Exit, OpenPosition, StopMove
from app.engine.contract.events import EngineEventRecord
from app.engine.contract.models import CandleNeed, MarketView


@dataclass(frozen=True, slots=True)
class StrategyState:
    """Capital, open positions and markets with an entry order still waiting, of one strategy inside its run."""

    run_strategy_id: int
    capital: Decimal
    positions: tuple[OpenPosition, ...]
    waiting_entry_markets: tuple[int, ...] = ()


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


class Strategy(ABC):
    """The signal layer: decides entries, exits and stop moves. It never talks about size or leverage."""

    name: str
    needs: tuple[CandleNeed, ...]  # candles it needs at every cycle, e.g. 200 of 5m and 50 of 1h

    @abstractmethod
    def decide(self, cycle: CycleInput) -> Decision: ...


class MarketDataLayer(ABC):
    @abstractmethod
    async def views(self, market_ids: tuple[int, ...], needs: tuple[CandleNeed, ...], now: datetime) -> tuple[MarketView, ...]:
        """The closed candles the strategy needs, for each of its markets."""


class RiskLayer(ABC):
    @abstractmethod
    async def check_entry(self, entry: Entry, state: StrategyState) -> Blocked | None:
        """The brakes: None when the entry may go on."""


class SizingLayer(ABC):
    @abstractmethod
    async def size(self, entry: Entry, market: MarketView, state: StrategyState) -> SizedEntry | Blocked:
        """Size from the risk per trade, with the strategy leverage and the stop before liquidation."""


class ExecutionLayer(ABC):
    """Sends orders: simulated in backtests and simulation, real with real money."""

    @abstractmethod
    async def open(self, run_strategy_id: int, sized: SizedEntry) -> None: ...

    @abstractmethod
    async def close(self, position: OpenPosition, exit_order: Exit) -> None: ...

    @abstractmethod
    async def move_stop(self, position: OpenPosition, move: StopMove) -> None: ...


class PortfolioLayer(ABC):
    @abstractmethod
    async def state(self, run_strategy_id: int) -> StrategyState: ...


class EventLog(ABC):
    @abstractmethod
    async def record(self, run_strategy_id: int, time: datetime, event: EngineEventRecord) -> None: ...
