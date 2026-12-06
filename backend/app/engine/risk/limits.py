"""Checks on the limits set by people (the numbers are in risk/models/risk_models.py)."""

from decimal import Decimal

from app.core.errors import ValidationError
from app.engine.risk.models.risk_models import StrategyLimits


def check_leverage(limits: StrategyLimits, leverage_cap: Decimal) -> None:
    """Raises ValidationError when a strategy leverage is not between 1x and the app cap."""
    if not Decimal(1) <= limits.leverage <= leverage_cap:
        raise ValidationError(
            f"Leverage {limits.leverage} must be between 1 and the app cap {leverage_cap}",
            code="leverage_out_of_range",
        )
