"""Tables of the market data: markets, 1-minute candles, funding, data anomalies, market caps.

A market is one source + market type + symbol (e.g. binance, perpetual, BTC/USDT).
Candles and funding point to it, so several sources can sit side by side.
Market caps belong to the coin (base asset), not to a market.
"""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TypedDict

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.types import MarketType
from app.db.base import Base, TimestampMixin

# Shape of the JSON `details` column of `data_anomalies`, one per anomaly kind.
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


class AnomalyKind(StrEnum):
    GAP = "gap"  # missing candles
    SUSPICIOUS = "suspicious"  # real but odd candles, e.g. a flash crash
    CORRECTED = "corrected"  # a candle the source changed after we stored it


class AnomalyStatus(StrEnum):
    TO_REVIEW = "to_review"
    FILLED = "filled"  # gap filled with approximated candles
    KEPT = "kept"  # left as it is


def _values(enum: type[StrEnum]) -> list[str]:
    return [member.value for member in enum]


class Market(Base):
    __tablename__ = "markets"
    __table_args__ = (UniqueConstraint("source", "market_type", "symbol", name="uq_markets_source_type_symbol"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(50))
    market_type: Mapped[MarketType] = mapped_column(Enum(MarketType, name="market_type", values_callable=_values))
    symbol: Mapped[str] = mapped_column(String(50))
    base_asset: Mapped[str] = mapped_column(String(20), index=True)
    # End (excluded) of the checked history: nothing before it is imported or filled again. None = not locked.
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CandleRecord(Base):
    """A 1-minute candle. Longer timeframes are derived by the database."""

    __tablename__ = "candles"

    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), primary_key=True)
    open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    open: Mapped[Decimal] = mapped_column(Numeric)
    high: Mapped[Decimal] = mapped_column(Numeric)
    low: Mapped[Decimal] = mapped_column(Numeric)
    close: Mapped[Decimal] = mapped_column(Numeric)
    volume: Mapped[Decimal] = mapped_column(Numeric)
    approximated: Mapped[bool] = mapped_column(default=False, server_default="false")


class FundingRate(Base):
    __tablename__ = "funding_rates"

    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), primary_key=True)
    funding_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    rate: Mapped[Decimal] = mapped_column(Numeric)


class DataAnomaly(TimestampMixin, Base):
    __tablename__ = "data_anomalies"

    id: Mapped[int] = mapped_column(primary_key=True)
    market_id: Mapped[int] = mapped_column(ForeignKey("markets.id"), index=True)
    kind: Mapped[AnomalyKind] = mapped_column(Enum(AnomalyKind, name="anomaly_kind", values_callable=_values))
    status: Mapped[AnomalyStatus] = mapped_column(
        Enum(AnomalyStatus, name="anomaly_status", values_callable=_values),
        default=AnomalyStatus.TO_REVIEW,
        server_default=AnomalyStatus.TO_REVIEW.value,
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    details: Mapped[AnomalyDetails] = mapped_column(JSONB, default=dict, server_default="{}")
    note: Mapped[str | None] = mapped_column(String(2000))


class MarketCap(Base):
    """Hourly market cap of a coin, for example BTC. Same value for its spot and perpetual markets."""

    __tablename__ = "market_caps"

    base_asset: Mapped[str] = mapped_column(String(20), primary_key=True)
    source: Mapped[str] = mapped_column(String(50), primary_key=True)
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    market_cap: Mapped[Decimal] = mapped_column(Numeric)
