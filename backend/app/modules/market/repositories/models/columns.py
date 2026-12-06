"""Shapes of the market data columns: the JSON `details` of `data_anomalies` and the price columns of `candles`."""

from decimal import Decimal
from typing import TYPE_CHECKING, TypedDict

from app.engine.models.market import Candle

if TYPE_CHECKING:
    from app.modules.market.repositories.models.tables import CandleRecord

# Shape of the JSON `details` column of `data_anomalies`, one per anomaly type.
# Prices are written as text, so the exact Decimal value survives the round trip.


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


class PriceValues(TypedDict):
    """Prices and volume of one candle, compared as Decimal (100.5 equals 100.50)."""

    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal


def price_values(candle: "Candle | CandleRecord") -> PriceValues:
    """Prices and volume of a candle, stored or just downloaded."""
    return PriceValues(open=candle.open, high=candle.high, low=candle.low, close=candle.close, volume=candle.volume)
