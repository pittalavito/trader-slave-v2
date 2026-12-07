"""Local highs and lows of the window, and the small measures every pattern uses."""

from collections.abc import Sequence

from app.modules.strategies.pattern.models.pattern_models import Extremes, PointPair


def local_maxima(highs: Sequence[float], look_back: int) -> list[int]:
    """Indexes of the bars whose high is strictly higher than the `look_back` bars before and after."""
    return [i for i in range(look_back, len(highs) - look_back) if all(highs[i] > highs[j] for j in _around(i, look_back))]


def local_minima(lows: Sequence[float], look_back: int) -> list[int]:
    """Indexes of the bars whose low is strictly lower than the `look_back` bars before and after."""
    return [i for i in range(look_back, len(lows) - look_back) if all(lows[i] < lows[j] for j in _around(i, look_back))]


def difference(first: float, second: float) -> float:
    """Distance between two prices as a fraction of the first, e.g. 100 and 101 -> 0.01."""
    return abs(first - second) / first


def lowest(values: Sequence[float], start: int, end: int) -> int:
    """Index of the lowest value between `start` and `end`, both included (the first one on ties)."""
    return min(range(start, end + 1), key=lambda i: values[i])


def highest(values: Sequence[float], start: int, end: int) -> int:
    """Index of the highest value between `start` and `end`, both included (the first one on ties)."""
    return max(range(start, end + 1), key=lambda i: values[i])


def _around(index: int, look_back: int) -> list[int]:
    return [j for j in range(index - look_back, index + look_back + 1) if j != index]


def point_pairs(extremes: Extremes, min_distance: int) -> list[PointPair]:
    """Pairs the i-th high with the i-th low, as the old code did, keeping pairs with both points far enough apart.

    The old check was strict: high and low must be more than `min_distance` bars apart, on both pairs.
    """
    pairs: list[PointPair] = []
    for i in range(min(len(extremes.maxima), len(extremes.minima)) - 1):
        pair = PointPair(extremes.maxima[i], extremes.maxima[i + 1], extremes.minima[i], extremes.minima[i + 1])
        if abs(pair.high1 - pair.low1) > min_distance and abs(pair.high2 - pair.low2) > min_distance:
            pairs.append(pair)
    return pairs
