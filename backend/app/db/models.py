"""Imports every model, so Alembic and the tests see all tables."""

from app.db.base import Base
from app.modules.cost_profiles.models.tables import CostProfile
from app.modules.engine_commands.tables import EngineCommand
from app.modules.engine_runs.models.tables import (
    EngineEquitySnapshot,
    EngineEvent,
    EngineOrder,
    EnginePosition,
    EngineRun,
    EngineRunStrategy,
    EngineRunStrategyMarket,
)
from app.modules.jobs.tables import Job
from app.modules.market.models.tables import CandleRecord, DataAnomaly, FundingRate, Market, MarketCap
from app.modules.users.models.tables import User

__all__ = [
    "Base",
    "CandleRecord",
    "CostProfile",
    "DataAnomaly",
    "EngineCommand",
    "EngineEquitySnapshot",
    "EngineEvent",
    "EngineOrder",
    "EnginePosition",
    "EngineRun",
    "EngineRunStrategy",
    "EngineRunStrategyMarket",
    "FundingRate",
    "Job",
    "Market",
    "MarketCap",
    "User",
]
