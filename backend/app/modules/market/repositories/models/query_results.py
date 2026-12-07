"""Results of queries that are not a table (projections)."""

from dataclasses import dataclass
from datetime import datetime

from app.core.models.enums import MarketType


@dataclass(frozen=True, slots=True)
class MarketSummary:
    """What is stored for one market: period, candles and anomalies still waiting for a decision."""

    market_id: int
    source: str
    market_type: MarketType
    symbol: str
    first_time: datetime | None
    last_time: datetime | None
    candles: int
    gaps_to_review: int
    suspicious_to_review: int  # suspicious or corrected candles
    locked_until: datetime | None  # end of the locked history, None if not locked
