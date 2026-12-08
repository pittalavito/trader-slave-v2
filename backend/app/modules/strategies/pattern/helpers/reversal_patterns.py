"""Reversal patterns: tops and bottoms (double, triple, head and shoulders, rounding) and wedges.

Ported from the old PatternUtils. Fixed on purpose: double bottom takes the highest bar between the two lows
(the old code took the lowest), and the two wedges have their own checks (the old ones were identical and
described a converging triangle).
"""

from collections.abc import Sequence
from itertools import pairwise

from app.modules.strategies.pattern.helpers.extremes import difference, highest, lowest, point_pairs
from app.modules.strategies.pattern.models.enums import PatternType
from app.modules.strategies.pattern.models.pattern_models import Bars, DetectedPattern, DetectionParams, Extremes


def double_tops(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Two equal highs with a dip between them."""
    found: list[DetectedPattern] = []
    for first, second in _spaced(extremes.maxima, 2, params.min_distance):
        if difference(bars.highs[first], bars.highs[second]) > params.tolerance:
            continue
        dip = lowest(bars.lows, first, second)
        if bars.lows[dip] < bars.highs[first]:
            found.append(DetectedPattern(PatternType.DOUBLE_TOP, (first, dip, second)))
    return found


def double_bottoms(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Two equal lows with a rise between them."""
    found: list[DetectedPattern] = []
    for first, second in _spaced(extremes.minima, 2, params.min_distance):
        if difference(bars.lows[first], bars.lows[second]) > params.tolerance:
            continue
        rise = highest(bars.highs, first, second)
        if bars.highs[rise] > bars.lows[first]:
            found.append(DetectedPattern(PatternType.DOUBLE_BOTTOM, (first, rise, second)))
    return found


def head_and_shoulders(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Three highs, the middle one (head) above two equal ones (shoulders)."""
    found: list[DetectedPattern] = []
    for left, head, right in _spaced(extremes.maxima, 3, params.min_distance):
        highs = bars.highs
        if highs[head] <= highs[left] or highs[head] <= highs[right] or difference(highs[left], highs[right]) > params.tolerance:
            continue
        points = (left, lowest(bars.lows, left, head), head, lowest(bars.lows, head, right), right)
        found.append(DetectedPattern(PatternType.HEAD_SHOULDERS, points))
    return found


def inverse_head_and_shoulders(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Three lows, the middle one (head) below two equal ones (shoulders)."""
    found: list[DetectedPattern] = []
    for left, head, right in _spaced(extremes.minima, 3, params.min_distance):
        lows = bars.lows
        if lows[head] >= lows[left] or lows[head] >= lows[right] or difference(lows[left], lows[right]) > params.tolerance:
            continue
        points = (left, highest(bars.highs, left, head), head, highest(bars.highs, head, right), right)
        found.append(DetectedPattern(PatternType.INVERSE_HEAD_SHOULDERS, points))
    return found


def triple_tops(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Three equal highs with a dip somewhere between them."""
    found: list[DetectedPattern] = []
    for first, second, third in _spaced(extremes.maxima, 3, params.min_distance):
        if not _all_equal(bars.highs, (first, second, third), params.tolerance):
            continue
        dip = lowest(bars.lows, first, third)
        if bars.lows[dip] < bars.highs[first]:
            found.append(DetectedPattern(PatternType.TRIPLE_TOP, (first, second, third, dip)))
    return found


def triple_bottoms(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Three equal lows with a rise somewhere between them."""
    found: list[DetectedPattern] = []
    for first, second, third in _spaced(extremes.minima, 3, params.min_distance):
        if not _all_equal(bars.lows, (first, second, third), params.tolerance):
            continue
        rise = highest(bars.highs, first, third)
        if bars.highs[rise] > bars.lows[first]:
            found.append(DetectedPattern(PatternType.TRIPLE_BOTTOM, (first, second, third, rise)))
    return found


def rounding_tops(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Three highs, the middle one higher and the outer two equal."""
    found: list[DetectedPattern] = []
    for first, middle, last in _spaced(extremes.maxima, 3, params.min_distance):
        highs = bars.highs
        if highs[middle] > highs[first] and highs[middle] > highs[last] and difference(highs[first], highs[last]) <= params.tolerance:
            found.append(DetectedPattern(PatternType.ROUNDING_TOP, (first, middle, last)))
    return found


def rounding_bottoms(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Three lows, the middle one lower and the outer two equal."""
    found: list[DetectedPattern] = []
    for first, middle, last in _spaced(extremes.minima, 3, params.min_distance):
        lows = bars.lows
        if lows[middle] < lows[first] and lows[middle] < lows[last] and difference(lows[first], lows[last]) <= params.tolerance:
            found.append(DetectedPattern(PatternType.ROUNDING_BOTTOM, (first, middle, last)))
    return found


def rising_wedges(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Highs and lows both rising, the lows faster: the two lines close in while going up."""
    found: list[DetectedPattern] = []
    for pair in point_pairs(extremes, params.min_distance):
        high_rise = bars.highs[pair.high2] - bars.highs[pair.high1]
        low_rise = bars.lows[pair.low2] - bars.lows[pair.low1]
        if high_rise > 0 and low_rise > high_rise:
            found.append(DetectedPattern(PatternType.RISING_WEDGE, pair.span))
    return found


def falling_wedges(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Highs and lows both falling, the highs faster: the two lines close in while going down."""
    found: list[DetectedPattern] = []
    for pair in point_pairs(extremes, params.min_distance):
        high_drop = bars.highs[pair.high1] - bars.highs[pair.high2]
        low_drop = bars.lows[pair.low1] - bars.lows[pair.low2]
        if low_drop > 0 and high_drop > low_drop:
            found.append(DetectedPattern(PatternType.FALLING_WEDGE, pair.span))
    return found


def _spaced(points: Sequence[int], count: int, min_distance: int) -> list[tuple[int, ...]]:
    """Runs of `count` consecutive points where each gap is at least `min_distance` bars."""
    runs = (tuple(points[i : i + count]) for i in range(len(points) - count + 1))
    return [run for run in runs if all(b - a >= min_distance for a, b in pairwise(run))]


def _all_equal(values: Sequence[float], points: tuple[int, ...], tolerance: float) -> bool:
    """True when each point is within `tolerance` of the next one."""
    return all(difference(values[a], values[b]) <= tolerance for a, b in pairwise(points))
