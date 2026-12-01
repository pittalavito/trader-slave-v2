"""Shape of the JSON `details` column of `data_anomalies`, one per anomaly kind.

Prices are written as text, so the exact Decimal value survives the round trip.
"""

from typing import TypedDict


class PriceTexts(TypedDict):
    """Prices and volume of one candle, as text."""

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
