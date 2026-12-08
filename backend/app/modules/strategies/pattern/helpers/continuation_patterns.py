"""Continuation patterns: triangles, flag, pennant and rectangle.

Ported from the old PatternUtils. Fixed on purpose: the pennant was an exact copy of the symmetrical triangle;
now it also needs a strong move just before it (the "pole", parameter `pennant_pole`). A window with no
range at all (every bar the same price) is not a rectangle: the old code divided by zero there.
"""

from itertools import pairwise

from app.modules.strategies.pattern.helpers.extremes import difference, point_pairs
from app.modules.strategies.pattern.models.enums import PatternType
from app.modules.strategies.pattern.models.pattern_models import Bars, DetectedPattern, DetectionParams, Extremes, PointPair


def ascending_triangles(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Two equal lows with highs that never go down between them."""
    found: list[DetectedPattern] = []
    for first, second in pairwise(extremes.minima):
        if second - first < params.min_distance or difference(bars.lows[first], bars.lows[second]) > params.tolerance:
            continue
        if all(bars.highs[j] <= bars.highs[j + 1] for j in range(first, second)):
            found.append(DetectedPattern(PatternType.ASCENDING_TRIANGLE, tuple(range(first, second + 1))))
    return found


def descending_triangles(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Two equal highs with lows that never go up between them."""
    found: list[DetectedPattern] = []
    for first, second in pairwise(extremes.maxima):
        if second - first < params.min_distance or difference(bars.highs[first], bars.highs[second]) > params.tolerance:
            continue
        if all(bars.lows[j] >= bars.lows[j + 1] for j in range(first, second)):
            found.append(DetectedPattern(PatternType.DESCENDING_TRIANGLE, tuple(range(first, second + 1))))
    return found


def symmetrical_triangles(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """Two equal highs and two equal lows (the old check, kept as it was)."""
    return [
        DetectedPattern(PatternType.SYMMETRICAL_TRIANGLE, pair.span)
        for pair in point_pairs(extremes, params.min_distance)
        if _has_equal_sides(bars, pair, params.tolerance)
    ]


def pennants(bars: Bars, extremes: Extremes, params: DetectionParams) -> list[DetectedPattern]:
    """A symmetrical triangle right after a strong move (the pole) of at least `pennant_pole`.

    The pole is measured on the closes: from `look_back` bars before the pattern to its first bar,
    e.g. 100 -> 103 is a 3% pole. The pennant stays neutral (both ways), as in the old code.
    """
    found: list[DetectedPattern] = []
    for pair in point_pairs(extremes, params.min_distance):
        if _has_equal_sides(bars, pair, params.tolerance) and _has_pole(bars, pair.span[0], params):
            found.append(DetectedPattern(PatternType.PENNANT, pair.span))
    return found


def flags(bars: Bars, params: DetectionParams) -> list[DetectedPattern]:
    """`look_back` bars, each inside the previous one: lower high and higher low.

    As in the old code, the last bar of the stretch is not checked.
    """
    found: list[DetectedPattern] = []
    for start in range(len(bars) - params.look_back):
        stretch = range(start, start + params.look_back)
        if all(_is_inside(bars, j) for j in stretch[1:-1]):
            found.append(DetectedPattern(PatternType.FLAG, tuple(stretch)))
    return found


def rectangles(bars: Bars, params: DetectionParams) -> list[DetectedPattern]:
    """`look_back` bars all touching both the top and the bottom of the stretch, within `tolerance` of its range."""
    found: list[DetectedPattern] = []
    for start in range(len(bars) - params.look_back):
        stretch = tuple(range(start, start + params.look_back))
        top = max(bars.highs[j] for j in stretch)
        bottom = min(bars.lows[j] for j in stretch)
        size = top - bottom
        if size <= 0:
            continue
        if all((top - bars.highs[j]) / size <= params.tolerance and (bars.lows[j] - bottom) / size <= params.tolerance for j in stretch):
            found.append(DetectedPattern(PatternType.RECTANGLE, stretch))
    return found


def _has_equal_sides(bars: Bars, pair: PointPair, tolerance: float) -> bool:
    return (
        difference(bars.highs[pair.high1], bars.highs[pair.high2]) <= tolerance
        and difference(bars.lows[pair.low1], bars.lows[pair.low2]) <= tolerance
    )


def _has_pole(bars: Bars, start: int, params: DetectionParams) -> bool:
    base = start - params.look_back
    return base >= 0 and difference(bars.closes[base], bars.closes[start]) >= params.pennant_pole


def _is_inside(bars: Bars, index: int) -> bool:
    return bars.highs[index] < bars.highs[index - 1] and bars.lows[index] > bars.lows[index - 1]
