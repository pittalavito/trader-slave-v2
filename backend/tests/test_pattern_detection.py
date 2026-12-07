"""Pattern detectors on hand-made bars: each bar is its close with high = close + 0.1 and low = close - 0.1."""

from app.engine.models.enums import DirectionType
from app.modules.strategies.pattern.helpers import continuation_patterns as cont
from app.modules.strategies.pattern.helpers import reversal_patterns as rev
from app.modules.strategies.pattern.helpers.pattern_detection import confirmed_patterns, confirms, newest, signal
from app.modules.strategies.pattern.models.enums import PatternType
from app.modules.strategies.pattern.models.pattern_models import Bars, DetectedPattern, DetectionParams, Extremes

PARAMS = DetectionParams(look_back=3, tolerance=0.01, min_distance=3, pennant_pole=0.02)

# Lows at bars 3 and 9 (11 and 11.05), highest bar between them is 6, last close breaks out above it.
DOUBLE_BOTTOM = (14, 13, 12, 11, 12, 13, 14, 13, 12, 11.05, 12, 13, 14, 16)
# The same, upside down: highs at 3 and 9, lowest bar between them is 6, last close breaks out below it.
DOUBLE_TOP = tuple(30 - close for close in DOUBLE_BOTTOM)


def bars(closes: tuple[float, ...]) -> Bars:
    return Bars(tuple(c + 0.1 for c in closes), tuple(c - 0.1 for c in closes), tuple(closes))


def lines(highs: list[float], lows: list[float]) -> Bars:
    """Bars from explicit highs and lows (close in the middle)."""
    return Bars(tuple(highs), tuple(lows), tuple((h + low) / 2 for h, low in zip(highs, lows, strict=True)))


def test_double_bottom_takes_the_highest_bar_between_the_lows() -> None:
    found = confirmed_patterns(bars(DOUBLE_BOTTOM), PARAMS)
    assert found == [DetectedPattern(PatternType.DOUBLE_BOTTOM, (3, 6, 9))]  # the old code took bar 3 or 9 as the middle point
    assert signal(newest(found)) is DirectionType.LONG


def test_double_top_gives_a_short_signal() -> None:
    found = confirmed_patterns(bars(DOUBLE_TOP), PARAMS)
    assert [pattern.pattern_type for pattern in found] == [PatternType.DOUBLE_TOP]
    assert signal(newest(found)) is DirectionType.SHORT


def test_a_pattern_without_breakout_is_ignored() -> None:
    assert confirmed_patterns(bars((*DOUBLE_BOTTOM[:-1], 13.5)), PARAMS) == []


def test_window_too_short_finds_nothing() -> None:
    assert confirmed_patterns(bars(DOUBLE_BOTTOM[:6]), PARAMS) == []


def test_rising_and_falling_wedges_have_their_own_checks() -> None:
    highs, lows = [20.0] * 20, [10.0] * 20
    highs[2], highs[12], lows[6], lows[16] = 20, 21, 10, 12  # both rise, lows faster
    extremes = Extremes(maxima=(2, 12), minima=(6, 16))
    assert [p.pattern_type for p in rev.rising_wedges(lines(highs, lows), extremes, PARAMS)] == [PatternType.RISING_WEDGE]
    assert rev.falling_wedges(lines(highs, lows), extremes, PARAMS) == []

    highs[12], lows[16] = 18, 9.5  # both fall, highs faster
    assert [p.pattern_type for p in rev.falling_wedges(lines(highs, lows), extremes, PARAMS)] == [PatternType.FALLING_WEDGE]
    assert rev.rising_wedges(lines(highs, lows), extremes, PARAMS) == []


def test_pennant_needs_a_pole_before_the_triangle() -> None:
    highs, lows = [20.0] * 20, [10.0] * 20
    extremes = Extremes(maxima=(6, 14), minima=(10, 18))
    flat = lines(highs, lows)
    assert len(cont.symmetrical_triangles(flat, extremes, PARAMS)) == 1
    assert cont.pennants(flat, extremes, PARAMS) == []

    highs[3], lows[3] = 18, 8  # close 13 three bars before the start (bar 6, close 15): a 15% pole
    assert [p.pattern_type for p in cont.pennants(lines(highs, lows), extremes, PARAMS)] == [PatternType.PENNANT]


def test_rectangle_skips_a_window_without_range() -> None:
    assert cont.rectangles(lines([10.0] * 8, [10.0] * 8), PARAMS) == []
    assert len(cont.rectangles(lines([11.0] * 8, [10.0] * 8), PARAMS)) == 5


def test_newest_patterns_that_disagree_give_no_signal() -> None:
    up = DetectedPattern(PatternType.DOUBLE_BOTTOM, (1, 5, 9))
    down = DetectedPattern(PatternType.DOUBLE_TOP, (2, 6, 9))
    older = DetectedPattern(PatternType.TRIPLE_TOP, (0, 2, 4, 3))
    latest = newest([older, up, down])
    assert latest == [up, down]
    assert signal(latest) is None
    assert signal([DetectedPattern(PatternType.FLAG, (7, 8, 9))]) is None  # neutral alone opens nothing


def test_confirms_the_position_way_or_a_neutral_pattern() -> None:
    up = [DetectedPattern(PatternType.DOUBLE_BOTTOM, (1, 5, 9))]
    assert confirms(up, DirectionType.LONG)
    assert not confirms(up, DirectionType.SHORT)
    assert confirms([DetectedPattern(PatternType.RECTANGLE, (7, 8, 9))], DirectionType.SHORT)
    assert not confirms([], DirectionType.LONG)
