"""The `cost_profiles` table."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Enum, Numeric, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models.enums import MarketType
from app.db.base import Base, TimestampMixin
from app.modules.cost_profiles.repositories.models.columns import QuantityRule


class CostProfile(TimestampMixin, Base):
    """Fees and slippage of one exchange and market type, e.g. "Kraken perpetual". Funding is read elsewhere.

    Fees and slippages are fractions (0.0005 = 0.05%); `slippages` and `quantity_rules` are by coin, e.g. {"SOL": "0.0008"}.
    """

    __tablename__ = "cost_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    market_type: Mapped[MarketType] = mapped_column(
        Enum(MarketType, name="market_type", values_callable=lambda members: [member.value for member in members])
    )
    maker_fee: Mapped[Decimal] = mapped_column(Numeric)
    taker_fee: Mapped[Decimal] = mapped_column(Numeric)
    default_slippage: Mapped[Decimal] = mapped_column(Numeric)
    slippages: Mapped[dict[str, str]] = mapped_column(JSONB, default=dict, server_default="{}")
    quantity_rules: Mapped[dict[str, QuantityRule]] = mapped_column(JSONB, default=dict, server_default="{}")
    note: Mapped[str | None] = mapped_column(String(2000))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
