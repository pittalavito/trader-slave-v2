"""What the cost profile API returns."""

from datetime import datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel

from app.core.models.enums import MarketType
from app.modules.cost_profiles.repositories.models.tables import CostProfile


class QuantityRuleResponse(BaseModel):
    step: Decimal
    minimum: Decimal


class CostProfileResponse(BaseModel):
    """One profile with all its values. Fees and slippages are fractions (0.0005 = 0.05%)."""

    id: int
    name: str
    market_type: MarketType
    maker_fee: Decimal
    taker_fee: Decimal
    default_slippage: Decimal
    slippages: dict[str, Decimal]
    quantity_rules: dict[str, QuantityRuleResponse]
    note: str | None
    updated_at: datetime

    @classmethod
    def from_profile(cls, profile: CostProfile) -> Self:
        return cls(
            id=profile.id,
            name=profile.name,
            market_type=profile.market_type,
            maker_fee=profile.maker_fee,
            taker_fee=profile.taker_fee,
            default_slippage=profile.default_slippage,
            slippages={coin: Decimal(value) for coin, value in profile.slippages.items()},
            quantity_rules={
                coin: QuantityRuleResponse(step=Decimal(r["step"]), minimum=Decimal(r["minimum"]))
                for coin, r in profile.quantity_rules.items()
            },
            note=profile.note,
            updated_at=profile.updated_at,
        )
