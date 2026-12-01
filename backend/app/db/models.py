"""Imports every model, so Alembic and the tests see all tables."""

from app.db.base import Base
from app.engine.commands import EngineCommand
from app.modules.jobs.repositories.models.tables import Job
from app.modules.market.repositories.models.tables import CandleRecord, DataAnomaly, FundingRate, Market, MarketCap
from app.modules.users.repositories.models.tables import User

__all__ = ["Base", "CandleRecord", "DataAnomaly", "EngineCommand", "FundingRate", "Job", "Market", "MarketCap", "User"]
