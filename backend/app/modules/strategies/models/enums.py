"""Fixed choices of the strategy parameters."""

from enum import StrEnum


class ParamValueType(StrEnum):
    """How a parameter is written: a fraction (0.0175 = 1.75%, shown in % by the form) or a whole number."""

    FRACTION = "fraction"
    INTEGER = "integer"
