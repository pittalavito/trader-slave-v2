"""Parameters of queries that are more than a plain value."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class QualityThresholds:
    """A 1-minute candle is suspicious if it moves more than `max_move` from the previous close,
    or if its high-low range exceeds `max_range` (fractions: 0.1 = 10%)."""

    max_move: Decimal
    max_range: Decimal
