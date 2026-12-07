"""Finds the 16 patterns in a window, keeps those confirmed by the last close and reads the newest ones.

"Newest" means the patterns ending on the most recent bar. The old code meant the same but took the oldest
by mistake (it sorted newest first and then read the last item). When several patterns end on the same bar
and point opposite ways, there is no signal.
"""

from collections.abc import Callable, Sequence

from app.engine.models.enums import DirectionType
from app.engine.models.market import Candle
from app.modules.strategies.pattern.helpers import continuation_patterns as cont
from app.modules.strategies.pattern.helpers import reversal_patterns as rev
from app.modules.strategies.pattern.helpers.extremes import local_maxima, local_minima
from app.modules.strategies.pattern.models.enums import PatternBiasType
from app.modules.strategies.pattern.models.pattern_models import Bars, DetectedPattern, DetectionParams, Extremes

type Detector = Callable[[Bars, Extremes, DetectionParams], list[DetectedPattern]]

_DETECTORS: tuple[Detector, ...] = (
    rev.double_tops,
    rev.double_bottoms,
    rev.head_and_shoulders,
    rev.inverse_head_and_shoulders,
    rev.triple_tops,
    rev.triple_bottoms,
    rev.rounding_tops,
    rev.rounding_bottoms,
    cont.ascending_triangles,
    cont.descending_triangles,
    cont.symmetrical_triangles,
    cont.pennants,
    rev.rising_wedges,
    rev.falling_wedges,
)

_DIRECTIONS = {PatternBiasType.BULLISH: DirectionType.LONG, PatternBiasType.BEARISH: DirectionType.SHORT}


def bars_of(candles: Sequence[Candle]) -> Bars:
    """Highs, lows and closes of the candles, oldest first."""
    return Bars(
        highs=tuple(float(c.high) for c in candles),
        lows=tuple(float(c.low) for c in candles),
        closes=tuple(float(c.close) for c in candles),
    )


def confirmed_patterns(bars: Bars, params: DetectionParams) -> list[DetectedPattern]:
    """Every pattern in the window whose breakout the last close confirms.

    Returns nothing when the window is too short to have a single local high or low.
    """
    if len(bars) <= 2 * params.look_back:
        return []
    extremes = Extremes(tuple(local_maxima(bars.highs, params.look_back)), tuple(local_minima(bars.lows, params.look_back)))
    found = [pattern for detect in _DETECTORS for pattern in detect(bars, extremes, params)]
    found += cont.flags(bars, params) + cont.rectangles(bars, params)
    return [pattern for pattern in found if is_breakout_confirmed(bars, pattern)]


def is_breakout_confirmed(bars: Bars, pattern: DetectedPattern) -> bool:
    """The last close is out of the pattern: above its highest high (bullish), below its lowest low (bearish), either (both)."""
    close = bars.closes[-1]
    is_above = close > max(bars.highs[i] for i in pattern.indexes)
    is_below = close < min(bars.lows[i] for i in pattern.indexes)
    if pattern.bias is PatternBiasType.BULLISH:
        return is_above
    if pattern.bias is PatternBiasType.BEARISH:
        return is_below
    return is_above or is_below


def newest(patterns: Sequence[DetectedPattern]) -> list[DetectedPattern]:
    """The patterns ending on the most recent bar among those given (several can end on the same bar)."""
    if not patterns:
        return []
    last = max(pattern.last_index for pattern in patterns)
    return [pattern for pattern in patterns if pattern.last_index == last]


def signal(latest: Sequence[DetectedPattern]) -> DirectionType | None:
    """Long for bullish, short for bearish; None when they are neutral only, disagree, or there are none."""
    directions = {_DIRECTIONS[p.bias] for p in latest if p.bias in _DIRECTIONS}
    return directions.pop() if len(directions) == 1 else None


def confirms(latest: Sequence[DetectedPattern], direction: DirectionType) -> bool:
    """True when one of the newest patterns points the position's way or is neutral (old confirmOrderSignal)."""
    return any(p.bias is PatternBiasType.BOTH or _DIRECTIONS.get(p.bias) is direction for p in latest)
