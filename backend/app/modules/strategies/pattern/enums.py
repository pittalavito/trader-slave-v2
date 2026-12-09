"""Fixed choices of the pattern strategy: the 16 patterns, their bias and their category."""

from enum import StrEnum


class PatternType(StrEnum):
    DOUBLE_TOP = "double_top"
    DOUBLE_BOTTOM = "double_bottom"
    HEAD_SHOULDERS = "head_shoulders"
    INVERSE_HEAD_SHOULDERS = "inverse_head_shoulders"
    TRIPLE_TOP = "triple_top"
    TRIPLE_BOTTOM = "triple_bottom"
    ROUNDING_TOP = "rounding_top"
    ROUNDING_BOTTOM = "rounding_bottom"
    ASCENDING_TRIANGLE = "ascending_triangle"
    DESCENDING_TRIANGLE = "descending_triangle"
    SYMMETRICAL_TRIANGLE = "symmetrical_triangle"
    FLAG = "flag"
    PENNANT = "pennant"
    RISING_WEDGE = "rising_wedge"
    FALLING_WEDGE = "falling_wedge"
    RECTANGLE = "rectangle"


class PatternBiasType(StrEnum):
    """Where a pattern points: up, down, or either way (a neutral pattern opens nothing but confirms any trend)."""

    BULLISH = "bullish"
    BEARISH = "bearish"
    BOTH = "both"


class PatternCategoryType(StrEnum):
    REVERSAL = "reversal"
    CONTINUATION = "continuation"
