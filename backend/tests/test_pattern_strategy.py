"""PatternStrategy decisions on hand-made candles, its entry filters, and its parameters in the registry."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.errors import ValidationError
from app.core.models.enums import Timeframe
from app.core.models.value_models import Symbol
from app.engine.interfaces import Strategy
from app.engine.models.decisions import CycleInput, LastClose, OpenPosition
from app.engine.models.enums import CloseReasonType, DirectionType
from app.engine.models.market import Candle, CandleNeed, MarketView
from app.modules.strategies import registry
from tests.pattern_samples import DOUBLE_BOTTOM, DOUBLE_TOP

T0 = datetime(2026, 1, 1, tzinfo=UTC)
SOL = Symbol("SOL", "USDT")


def candles_of(closes: tuple[float, ...], step: timedelta) -> tuple[Candle, ...]:
    return tuple(
        Candle(SOL, T0 + step * i, Decimal(str(c)), Decimal(str(c + 0.1)), Decimal(str(c - 0.1)), Decimal(str(c)), Decimal(1))
        for i, c in enumerate(closes)
    )


def market(closes: tuple[float, ...], timeframe: Timeframe = Timeframe.M5, hourly: tuple[float, ...] = ()) -> MarketView:
    candles = candles_of(closes, timedelta(seconds=timeframe.seconds))
    by_timeframe = {timeframe: candles, Timeframe.H1: candles_of(hourly, timedelta(hours=1))} if hourly else {timeframe: candles}
    return MarketView(1, SOL, by_timeframe, candles[-1].close)


def position(direction: DirectionType, entry: str) -> OpenPosition:
    price = Decimal(entry)
    return OpenPosition(7, 1, direction, Decimal(1), price, price, price, price, T0)


def strategy(**params: str) -> Strategy:
    return registry.build_strategy("pattern", {"look_back": "3", "trend_hours": "0", "trend_strength": "0", **params}, Timeframe.M5)


def test_needs_the_window_of_the_run_timeframe_and_the_trend_hours() -> None:
    no_filters = {"window": "100", "trend_hours": "0", "trend_strength": "0"}
    assert registry.build_strategy("pattern", no_filters, Timeframe.M15).needs == (CandleNeed(Timeframe.M15, 100),)
    assert registry.build_strategy("pattern", {"window": "100"}, Timeframe.M5).needs == (
        CandleNeed(Timeframe.M5, 100),
        CandleNeed(Timeframe.H1, 50),
    )
    assert registry.build_strategy("pattern", {"window": "30"}, Timeframe.H1).needs == (CandleNeed(Timeframe.H1, 50),)
    longer_strength = {"window": "100", "trend_hours": "20", "strength_hours": "60"}
    assert registry.build_strategy("pattern", longer_strength, Timeframe.M5).needs[1] == CandleNeed(Timeframe.H1, 60)


def test_reads_the_candles_of_the_run_timeframe() -> None:
    fifteen = registry.build_strategy("pattern", {"look_back": "3", "trend_hours": "0", "trend_strength": "0"}, Timeframe.M15)
    assert fifteen.decide(CycleInput(T0, (market(DOUBLE_BOTTOM, Timeframe.M15),), ())).entries
    assert fifteen.decide(CycleInput(T0, (market(DOUBLE_BOTTOM),), ())).entries == ()  # 5m candles are not its timeframe


def stop(minutes_ago: int, reason: CloseReasonType = CloseReasonType.STOP) -> LastClose:
    return LastClose(1, DirectionType.SHORT, reason, T0 - timedelta(minutes=minutes_ago))


def test_pause_after_a_stop_holds_entries_back() -> None:
    paused = strategy(stop_pause="12")  # 12 candles of 5m = 1 hour
    assert paused.decide(CycleInput(T0, (market(DOUBLE_BOTTOM),), (), (stop(30),))).entries == ()
    assert paused.decide(CycleInput(T0, (market(DOUBLE_BOTTOM),), (), (stop(60),))).entries
    assert paused.decide(CycleInput(T0, (market(DOUBLE_BOTTOM),), (), (stop(30, CloseReasonType.SIGNAL),))).entries
    assert strategy(stop_pause="0").decide(CycleInput(T0, (market(DOUBLE_BOTTOM),), (), (stop(0),))).entries


def test_trend_filter_takes_longs_only_above_the_hourly_average() -> None:
    filtered = strategy(trend_hours="3")
    rising, falling = (10.0, 11.0, 12.0), (12.0, 11.0, 10.0)
    assert filtered.decide(CycleInput(T0, (market(DOUBLE_BOTTOM, hourly=rising),), ())).entries
    assert filtered.decide(CycleInput(T0, (market(DOUBLE_BOTTOM, hourly=falling),), ())).entries == ()
    assert filtered.decide(CycleInput(T0, (market(DOUBLE_TOP, hourly=falling),), ())).entries
    assert filtered.decide(CycleInput(T0, (market(DOUBLE_BOTTOM, hourly=(10.0, 11.0)),), ())).entries == ()  # not enough hours yet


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


def test_only_a_fresh_breakout_opens_a_position() -> None:
    late = (*DOUBLE_BOTTOM, 16.5)  # the breakout happened one candle before the last
    assert strategy().decide(CycleInput(T0, (market(DOUBLE_BOTTOM),), ())).entries  # breakout on the last candle
    assert strategy().decide(CycleInput(T0, (market(late),), ())).entries == ()
    assert strategy(fresh_breakout="2").decide(CycleInput(T0, (market(late),), ())).entries
    assert strategy(fresh_breakout="0").decide(CycleInput(T0, (market(late),), ())).entries


def test_trend_strength_enters_only_when_the_price_went_straight() -> None:
    straight, zigzag = (10.0, 11.0, 12.0, 13.0), (10.0, 14.0, 10.0, 12.0)  # net 3 of 3 = 1; net 2 of 10 = 0.2
    strong = strategy(trend_strength="0.3", strength_hours="4")
    assert strong.decide(CycleInput(T0, (market(DOUBLE_BOTTOM, hourly=straight),), ())).entries
    assert strong.decide(CycleInput(T0, (market(DOUBLE_BOTTOM, hourly=zigzag),), ())).entries == ()
    assert strong.decide(CycleInput(T0, (market(DOUBLE_BOTTOM, hourly=straight[1:]),), ())).entries == ()  # not enough hours yet
    weak = strategy(trend_strength="0.1", strength_hours="4")
    assert weak.decide(CycleInput(T0, (market(DOUBLE_BOTTOM, hourly=zigzag),), ())).entries
    assert strategy(strength_hours="0").decide(CycleInput(T0, (market(DOUBLE_BOTTOM, hourly=zigzag),), ())).entries
