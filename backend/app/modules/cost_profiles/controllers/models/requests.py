"""What the cost profile API receives."""

from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.models.enums import MarketType
from app.modules.market.models.enums import ImportCoinType

MAX_FRACTION = Decimal("0.1")  # 10%: a fee or slippage above it is surely a typing mistake


class QuantityRuleRequest(BaseModel):
    """Quantities the exchange accepts for one coin: multiples of `step`, at least `minimum`."""

    step: Decimal = Field(gt=0)
    minimum: Decimal = Field(gt=0)


class CostProfileRequest(BaseModel):
    """A new profile or the new values of one. Fees and slippages are fractions (0.0005 = 0.05%).

    Coins left out of `slippages` use `default_slippage`; coins left out of `quantity_rules` cannot be backtested with this profile.
    """

    name: str = Field(min_length=1, max_length=100)
    market_type: MarketType
    maker_fee: Decimal = Field(ge=0, le=MAX_FRACTION)
    taker_fee: Decimal = Field(ge=0, le=MAX_FRACTION)
    default_slippage: Decimal = Field(ge=0, le=MAX_FRACTION)
    slippages: dict[ImportCoinType, Decimal] = Field(default_factory=dict)
    quantity_rules: dict[ImportCoinType, QuantityRuleRequest] = Field(default_factory=dict)
    note: str | None = Field(default=None, max_length=2000)
