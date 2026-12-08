"""What the backtest API receives: the launch form and the name of a run launched again."""

from datetime import date
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, Field, model_validator

from app.core.models.enums import Timeframe

MAX_SLIPPAGE_MULTIPLIER = 5  # x1 real, x2 or x3 to test a worse case


class StrategyRequest(BaseModel):
    """One strategy of the launch form. Fractions, not percentages: 0.01 = 1%."""

    strategy: str = Field(min_length=1, max_length=100)
    timeframe: Timeframe
    capital_share: Decimal = Field(gt=0, le=1)
    risk_per_trade: Decimal = Field(gt=0, le=Decimal("0.1"))
    leverage: Decimal = Field(ge=1)
    daily_loss_limit: Decimal | None = Field(default=None, gt=0, le=1)
    params: dict[str, str] = Field(default_factory=dict)
    market_ids: list[int] = Field(min_length=1)


class BacktestRequest(BaseModel):
    """The launch form: period (UTC days, end included), capital, costs and the portfolio brakes."""

    name: str = Field(min_length=1, max_length=200)
    period_start: date
    period_end: date
    starting_capital: Decimal = Field(gt=0)
    currency: str = Field(min_length=1, max_length=10)
    cost_profile_id: int
    slippage_multiplier: Decimal = Field(default=Decimal(1), ge=1, le=MAX_SLIPPAGE_MULTIPLIER)
    daily_loss_limit: Decimal | None = Field(default=None, gt=0, le=1)
    max_open_positions: int | None = Field(default=None, ge=1)
    strategies: list[StrategyRequest] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.period_end < self.period_start:
            raise ValueError("period_end must not be before period_start")
        if sum(item.capital_share for item in self.strategies) > 1:
            raise ValueError("the capital shares of the strategies must not exceed 1")
        return self


class RerunRequest(BaseModel):
    """Launch a run again with the same settings: only the new name changes."""

    name: str = Field(min_length=1, max_length=200)
