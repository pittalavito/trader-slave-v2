"""PatternStrategy decisions on hand-made 5-minute candles, and its parameters in the registry."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.errors import ValidationError
from app.core.models.enums import Timeframe
from app.core.models.value_models import Symbol
from app.engine.interfaces import Strategy
from app.engine.models.decisions import CycleInput, OpenPosition
from app.engine.models.enums import DirectionType
from app.engine.models.market import Candle, CandleNeed, MarketView
from app.modules.strategies import registry
from tests.test_pattern_detection import DOUBLE_BOTTOM, DOUBLE_TOP

T0 = datetime(2026, 1, 1, tzinfo=UTC)
SOL = Symbol("SOL", "USDT")


def market(closes: tuple[float, ...]) -> MarketView:
    candles = tuple(
        Candle(
            SOL, T0 + timedelta(minutes=5 * i), Decimal(str(c)), Decimal(str(c + 0.1)), Decimal(str(c - 0.1)), Decimal(str(c)), Decimal(1)
        )
        for i, c in enumerate(closes)
    )
    return MarketView(1, SOL, {Timeframe.M5: candles}, candles[-1].close)


def position(direction: DirectionType, entry: str) -> OpenPosition:
    price = Decimal(entry)
    return OpenPosition(7, 1, direction, Decimal(1), price, price, price, price, T0)


def strategy() -> Strategy:
    return registry.build_strategy("pattern", {"look_back": "3"})


def test_needs_the_window_of_5m_candles() -> None:
    assert registry.build_strategy("pattern", {"window": "100"}).needs == (CandleNeed(Timeframe.M5, 100),)


def test_bullish_breakout_opens_a_long_with_the_stop_below_the_close() -> None:
    decision = strategy().decide(CycleInput(T0, (market(DOUBLE_BOTTOM),), ()))
    (entry,) = decision.entries
    assert entry.direction is DirectionType.LONG
    assert entry.stop_price == Decimal(16) * Decimal("0.9825")
    assert "double_bottom" in entry.reason


def test_bearish_breakout_opens_a_short_with_the_stop_above_the_close() -> None:
    (entry,) = strategy().decide(CycleInput(T0, (market(DOUBLE_TOP),), ())).entries
    assert entry.direction is DirectionType.SHORT
    assert entry.stop_price == Decimal(14) * Decimal("1.0175")


def test_take_profit_closes_when_the_trend_is_not_confirmed() -> None:
    long = position(DirectionType.LONG, "13")  # take profit at 13.3575, close 14, newest pattern bearish
    decision = strategy().decide(CycleInput(T0, (market(DOUBLE_TOP),), (long,)))
    assert [exit_.position_id for exit_ in decision.exits] == [7]
    assert decision.entries == ()


def test_take_profit_waits_while_the_trend_is_confirmed() -> None:
    short = position(DirectionType.SHORT, "15")  # take profit at 14.5875, close 14, newest pattern bearish too
    assert strategy().decide(CycleInput(T0, (market(DOUBLE_TOP),), (short,))).exits == ()


def test_opposite_signal_is_ignored_while_a_position_is_open() -> None:
    long = position(DirectionType.LONG, "14")  # take profit not reached
    decision = strategy().decide(CycleInput(T0, (market(DOUBLE_TOP),), (long,)))
    assert decision.entries == () and decision.exits == ()


def test_registry_fills_defaults_and_checks_values() -> None:
    params = registry.resolve_params("pattern", {"stop_loss": "0.02"})
    assert params["stop_loss"] == "0.02" and params["window"] == "72" and params["pennant_pole"] == "0.02"
    with pytest.raises(ValidationError):
        registry.resolve_params("pattern", {"window": "7.5"})
    with pytest.raises(ValidationError):
        registry.resolve_params("pattern", {"stop_loss": "0.5"})
    with pytest.raises(ValidationError):
        registry.resolve_params("pattern", {"unknown": "1"})
