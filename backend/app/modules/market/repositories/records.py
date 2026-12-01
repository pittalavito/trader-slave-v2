"""Shapes the repositories take or return that are not tables: query parameters and query results."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.core.types import MarketType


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


@dataclass(frozen=True, slots=True)
class QualityThresholds:
    """A 1-minute candle is suspicious if it moves more than `max_move` from the previous close,
    or if its high-low range exceeds `max_range` (fractions: 0.1 = 10%)."""

    max_move: Decimal
    max_range: Decimal
