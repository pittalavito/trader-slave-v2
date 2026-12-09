"""Data of the market import of one month."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class ImportedMonth:
    """One month saved: its first moment (UTC) and how many candles were written."""

    market_id: int
    month: datetime
    candles: int
