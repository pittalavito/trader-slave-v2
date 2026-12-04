"""The numbers the risk and sizing layers work with, set by people, never by a strategy.

Decisions (engine design, 4/12/2026):
- risk per trade: share of the current strategy capital lost if the stop hits (1% to start);
- leverage: fixed per strategy, set by the admin under the app cap (3x to start, in the admin settings);
- daily brakes: 3% per strategy and 5% per portfolio to start; max 5 open positions per portfolio.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.core.errors import ValidationError

DEFAULT_RISK_PER_TRADE = Decimal("0.01")
DEFAULT_LEVERAGE_CAP = Decimal(3)
DEFAULT_STRATEGY_DAILY_LOSS = Decimal("0.03")
DEFAULT_PORTFOLIO_DAILY_LOSS = Decimal("0.05")
DEFAULT_MAX_OPEN_POSITIONS = 5


@dataclass(frozen=True, slots=True)
class StrategyLimits:
    leverage: Decimal  # used on perpetual markets; spot is always 1x
    risk_per_trade: Decimal = DEFAULT_RISK_PER_TRADE
    daily_loss_limit: Decimal | None = DEFAULT_STRATEGY_DAILY_LOSS  # None = no daily brake


@dataclass(frozen=True, slots=True)
class PortfolioLimits:
    leverage_cap: Decimal = DEFAULT_LEVERAGE_CAP
    daily_loss_limit: Decimal | None = DEFAULT_PORTFOLIO_DAILY_LOSS
    max_open_positions: int | None = DEFAULT_MAX_OPEN_POSITIONS


@dataclass(frozen=True, slots=True)
class MarketRules:
    """What the exchange accepts on one market: live from the exchange, in backtests from the run settings."""

    is_perpetual: bool
    quantity_step: Decimal  # quantities are multiples of it, e.g. 0.1 SOL
    min_quantity: Decimal


def check_leverage(limits: StrategyLimits, leverage_cap: Decimal) -> None:
    """Raises ValidationError when a strategy leverage is not between 1x and the app cap."""
    if not Decimal(1) <= limits.leverage <= leverage_cap:
        raise ValidationError(
            f"Leverage {limits.leverage} must be between 1 and the app cap {leverage_cap}",
            code="leverage_out_of_range",
        )
