"""Data of the pattern strategy: its parameters, the price bars it reads and the patterns it finds."""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from app.modules.strategies.pattern.models.enums import PatternBiasType, PatternCategoryType, PatternType

_B, _R, _N = PatternBiasType.BULLISH, PatternBiasType.BEARISH, PatternBiasType.BOTH
_REV, _CONT = PatternCategoryType.REVERSAL, PatternCategoryType.CONTINUATION

# Bias and category of every pattern, as in the old PatternType enum.
PATTERN_KINDS: dict[PatternType, tuple[PatternBiasType, PatternCategoryType]] = {
    PatternType.DOUBLE_TOP: (_R, _REV),
    PatternType.DOUBLE_BOTTOM: (_B, _REV),
    PatternType.HEAD_SHOULDERS: (_R, _REV),
    PatternType.INVERSE_HEAD_SHOULDERS: (_B, _REV),
    PatternType.TRIPLE_TOP: (_R, _REV),
    PatternType.TRIPLE_BOTTOM: (_B, _REV),
    PatternType.ROUNDING_TOP: (_R, _REV),
    PatternType.ROUNDING_BOTTOM: (_B, _REV),
    PatternType.ASCENDING_TRIANGLE: (_B, _CONT),
    PatternType.DESCENDING_TRIANGLE: (_R, _CONT),
    PatternType.SYMMETRICAL_TRIANGLE: (_N, _CONT),
    PatternType.FLAG: (_N, _CONT),
    PatternType.PENNANT: (_N, _CONT),
    PatternType.RISING_WEDGE: (_R, _REV),
    PatternType.FALLING_WEDGE: (_B, _REV),
    PatternType.RECTANGLE: (_N, _CONT),
}


@dataclass(frozen=True, slots=True)
class DetectionParams:
    """How patterns are recognised: bars on each side of a high or low, price tolerance, bars between points."""

    look_back: int  # a high is higher than the `look_back` bars before and after it
    tolerance: float  # two highs (or lows) are "equal" when they differ by at most this fraction, e.g. 0.01
    min_distance: int  # bars at least between two points of a pattern
    pennant_pole: float  # move before a pennant, as a fraction: without it the triangle is not a pennant


@dataclass(frozen=True, slots=True)
class PatternParams:
    """Every parameter of the strategy, from the resolved run parameters."""

    stop_loss: Decimal
    take_profit: Decimal
    window: int  # candles of the run timeframe
    detection: DetectionParams
    stop_pause: int = 0  # candles of the run timeframe without entries on a market after a stop; 0 = no pause
    trend_hours: int = 0  # hourly candles of the trend average; 0 = no trend filter
    fresh_breakout: int = 0  # enter only on a breakout within this many last candles; 0 = a breakout of any age
    trend_strength: Decimal = Decimal(0)  # minimum net move / total path over the strength hours, e.g. 0.3; 0 = no filter
    strength_hours: int = 0  # hourly candles over which the trend strength is measured; 0 = no strength filter

    @property
    def hourly_needed(self) -> int:
        """Hourly candles the filters read: the longest of the trend and strength windows that are on (0 = none)."""
        strength = self.strength_hours if self.trend_strength > 0 else 0
        return max(self.trend_hours, strength)

    @classmethod
    def from_params(cls, params: dict[str, str]) -> "PatternParams":
        """Builds the parameters from the run values, already resolved and checked by the registry.

        Args:
            params: Every parameter as text, e.g. {"stop_loss": "0.0175", "window": "72"}.

        Returns:
            The typed parameters.
        """
        detection = DetectionParams(
            look_back=int(params["look_back"]),
            tolerance=float(params["tolerance"]),
            min_distance=int(params["min_distance"]),
            pennant_pole=float(params["pennant_pole"]),
        )
        return cls(
            Decimal(params["stop_loss"]),
            Decimal(params["take_profit"]),
            int(params["window"]),
            detection,
            stop_pause=int(params["stop_pause"]),
            trend_hours=int(params["trend_hours"]),
            fresh_breakout=int(params["fresh_breakout"]),
            trend_strength=Decimal(params["trend_strength"]),
            strength_hours=int(params["strength_hours"]),
        )


@dataclass(frozen=True, slots=True)
class Bars:
    """Highs, lows and closes of the window, oldest first, as floats: the detection only compares them."""

    highs: tuple[float, ...]
    lows: tuple[float, ...]
    closes: tuple[float, ...]

    def __len__(self) -> int:
        return len(self.closes)


@dataclass(frozen=True, slots=True)
class DetectedPattern:
    """A pattern and the bars that draw it (indexes in the window)."""

    pattern_type: PatternType
    indexes: tuple[int, ...]

    @property
    def bias(self) -> PatternBiasType:
        """Where the pattern points: bullish, bearish or both."""
        return PATTERN_KINDS[self.pattern_type][0]

    @property
    def category(self) -> PatternCategoryType:
        """Reversal or continuation."""
        return PATTERN_KINDS[self.pattern_type][1]

    @property
    def last_index(self) -> int:
        """The newest bar of the pattern: it tells which pattern is the newest."""
        return max(self.indexes)


@dataclass(frozen=True, slots=True)
class Extremes:
    """Indexes of the local highs and lows of the window, computed once and shared by every detector."""

    maxima: tuple[int, ...]
    minima: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class PointPair:
    """The i-th and (i+1)-th local high together with the i-th and (i+1)-th local low (triangles, pennant, wedges)."""

    high1: int
    high2: int
    low1: int
    low2: int

    @property
    def span(self) -> tuple[int, ...]:
        """Every bar from the first point to the last: the pattern covers the whole stretch."""
        return tuple(range(min(self.high1, self.low1), max(self.high2, self.low2) + 1))


# One pattern detector: the window, its local highs and lows and the parameters in, the patterns found out.
type Detector = Callable[[Bars, Extremes, DetectionParams], list[DetectedPattern]]
