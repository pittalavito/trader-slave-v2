"""Shapes of the market data stored as JSON: the details of each kind of data anomaly.

Prices are stored as text, so the exact Decimal value survives the round trip through JSON.
"""

from decimal import Decimal
from typing import TypedDict


class PriceValues(TypedDict):
    """Prices and volume of one candle, compared as Decimal (100.5 equals 100.50)."""

    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal


class PriceTexts(TypedDict):
    """`PriceValues` written as text, for JSON."""

    open: str
    high: str
    low: str
    close: str
    volume: str


class GapDetails(TypedDict):
    missing_minutes: int


class SuspiciousDetails(PriceTexts):
    previous_close: str | None  # None for the first candle of the checked period


class CorrectedDetails(TypedDict):
    old: PriceTexts
    new: PriceTexts


AnomalyDetails = GapDetails | SuspiciousDetails | CorrectedDetails
