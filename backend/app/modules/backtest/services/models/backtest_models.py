"""Data of the backtest service: the job it runs from the queue and a run as read from the tables."""

from dataclasses import dataclass

from pydantic import BaseModel

from app.core.queue import MessageType
from app.modules.engine_runs.repositories.models.tables import EngineRun, EngineRunStrategy
from app.modules.market.repositories.models.tables import Market


@dataclass(frozen=True, slots=True)
class StoredRun:
    """A run as read from the tables: the run, its strategies in order, the markets of each and the market rows."""

    run: EngineRun
    strategies: list[EngineRunStrategy]
    market_ids: dict[int, list[int]]  # by run strategy
    markets: dict[int, Market]


class BacktestJob(BaseModel):
    run_id: int


BACKTEST = MessageType("backtest", BacktestJob)
