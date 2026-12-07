"""Imports every model, so Alembic and the tests see all tables."""

from app.db.base import Base
from app.modules.cost_profiles.repositories.models.tables import CostProfile
from app.modules.engine_commands.repositories.models.tables import EngineCommand
from app.modules.engine_runs.repositories.models.tables import (
    EngineEquitySnapshot,
    EngineEvent,
    EngineOrder,
    EnginePosition,
    EngineRun,
    EngineRunStrategy,
    EngineRunStrategyMarket,
)
from app.modules.jobs.repositories.models.tables import Job
from app.modules.market.repositories.models.tables import CandleRecord, DataAnomaly, FundingRate, Market, MarketCap
from app.modules.users.repositories.models.tables import User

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
