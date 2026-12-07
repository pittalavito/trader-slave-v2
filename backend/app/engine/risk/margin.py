"""Isolated margin rules, shared by the sizing layer and the simulated book.

Liquidation price as in the old project: entry x (1 -/+ 0.9 / leverage). Real exchanges compute it in
their own way; live, the engine reads it from the exchange once the position is open.
"""

from decimal import Decimal

from app.engine.models.enums import DirectionType

LIQUIDATION_MARGIN_SHARE = Decimal("0.9")  # share of the margin that can be lost before liquidation


def liquidation_price(direction: DirectionType, entry_price: Decimal, leverage: Decimal) -> Decimal:
    share = LIQUIDATION_MARGIN_SHARE / leverage
    return entry_price * (1 - share) if direction == DirectionType.LONG else entry_price * (1 + share)


def is_stop_before_liquidation(direction: DirectionType, stop_price: Decimal, liquidation: Decimal) -> bool:
    """The stop must be reached before the liquidation price, or the stop is useless."""
    return stop_price > liquidation if direction == DirectionType.LONG else stop_price < liquidation
