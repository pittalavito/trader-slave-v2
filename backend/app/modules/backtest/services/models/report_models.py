"""Data of the report service: the rows of one run and the points of its equity line."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.modules.engine_runs.repositories.models.tables import EnginePosition, EngineRun, EngineRunStrategy
from app.modules.market.repositories.models.tables import Market


@dataclass(frozen=True, slots=True)
class RunRows:
    """The rows of one run read for its report: the run, its strategies with their markets, and its positions."""

    run: EngineRun
    strategies: list[EngineRunStrategy]
    market_ids: dict[int, list[int]]  # by run strategy
    markets: dict[int, Market]
    positions: list[EnginePosition]


@dataclass(frozen=True, slots=True)
class EquityValue:
    """Equity of a run or of one strategy at one time."""

    time: datetime
    equity: Decimal


@dataclass(frozen=True, slots=True)
class Drawdown:
    max_drawdown: Decimal  # fraction of the peak, positive
    longest_recovery_hours: int | None


type Closes = dict[datetime, Decimal]  # close price by close time
