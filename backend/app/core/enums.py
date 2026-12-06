"""Fixed choices shared by the whole backend. Names end in `Type` or `Status`."""

from enum import StrEnum


class MarketType(StrEnum):
    """Spot: the real coin is bought and sold. Perpetual: futures with leverage, long and short, with funding."""

    SPOT = "spot"
    PERPETUAL = "perpetual"


class RoleType(StrEnum):
    ADMIN = "admin"
    USER = "user"
    OBSERVER = "observer"
