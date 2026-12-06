"""Data of one strategy cycle: which strategy it runs and the layers it uses."""

from dataclasses import dataclass

from app.engine.interfaces import EventLog, ExecutionLayer, MarketDataLayer, PortfolioLayer, RiskLayer, SizingLayer


@dataclass(frozen=True, slots=True)
class StrategySetup:
    """Which strategy of which run, and its markets."""

    run_strategy_id: int
    market_ids: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class CycleLayers:
    """The shared layers, the same for every strategy of a run."""

    market_data: MarketDataLayer
    risk: RiskLayer
    sizing: SizingLayer
    execution: ExecutionLayer
    portfolio: PortfolioLayer
    events: EventLog
