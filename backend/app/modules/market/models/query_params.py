"""Parameters of queries that are more than a plain value."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.core.models.enums import Timeframe


@dataclass(frozen=True, slots=True)
class QualityThresholds:
    """A 1-minute candle is suspicious if it moves more than `max_move` from the previous close,
    or if its high-low range exceeds `max_range` (fractions: 0.1 = 10%)."""

    max_move: Decimal
    max_range: Decimal


@dataclass(frozen=True, slots=True)
class CandlePageQuery:
    """One page of candles for the chart: the `limit` candles just before `before`, or just after `after`,
    or the latest ones if both are None."""

    market_id: int
    timeframe: Timeframe
    before: datetime | None = None
    after: datetime | None = None
    limit: int = 2000
