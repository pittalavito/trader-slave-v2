"""PatternStrategy: follows the newest confirmed chart pattern on the candles of the run timeframe."""

from datetime import datetime, timedelta
from decimal import Decimal

from app.core.models.enums import Timeframe
from app.engine.interfaces import Strategy
from app.engine.models.decisions import CycleInput, Decision, Entry, Exit, LastClose, OpenPosition
from app.engine.models.enums import DirectionType
from app.engine.models.market import Candle, CandleNeed, MarketView
from app.modules.strategies.models.enums import ParamValueType
from app.modules.strategies.models.strategy_models import ParamSpec, StrategyParams, StrategySpec
from app.modules.strategies.pattern.helpers.pattern_detection import bars_of, confirmed_patterns, confirms, is_fresh, newest, signal
from app.modules.strategies.pattern.helpers.pattern_filters import is_paused, is_trending, is_with_trend
from app.modules.strategies.pattern.models.pattern_models import DetectedPattern, PatternParams

NAME = "pattern"


class PatternStrategy(Strategy):
    """Enters on the newest confirmed pattern; leaves at the take profit unless the newest patterns still agree.

    Bullish pattern -> long, bearish -> short, stop at `stop_loss` from the last close. While a position is open
    an opposite signal is ignored, as in the old code; the engine closes the position at the stop. Optional filters
    hold an entry back: a pause on the market after a stop, the trend of the hourly average and how straight the price
    went in the last hours; and only a fresh breakout opens a position, never one that happened long before.
    """

    name = NAME

    def __init__(self, params: PatternParams, timeframe: Timeframe) -> None:
        self._params = params
        self._timeframe = timeframe
        self.needs = _needs(params, timeframe)

    def decide(self, cycle: CycleInput) -> Decision:
        """Looks at the last candles of every market and decides entries and exits.

        Args:
            cycle: The candles of each market, the open positions and the last close on each market.

        Returns:
            Entries for markets without a position, exits for positions at the take profit with the trend no longer confirmed.
        """
        positions = {position.market_id: position for position in cycle.positions}
        last_closes = {close.market_id: close for close in cycle.last_closes}
        entries: list[Entry] = []
        exits: list[Exit] = []
        for market in cycle.markets:
            candles = market.candles.get(self._timeframe, ())[-self._params.window :]
            if not candles:
                continue
            bars = bars_of(candles)
            latest = newest(confirmed_patterns(bars, self._params.detection))
            position = positions.get(market.market_id)
            if position is not None:
                exits += self._exit(position, candles[-1], latest)
            elif not self._is_paused(last_closes.get(market.market_id), cycle.now):
                entries += self._entry(market, candles[-1], latest) if is_fresh(bars, latest, self._params.fresh_breakout) else []
        return Decision(entries=tuple(entries), exits=tuple(exits))

    def _is_paused(self, last_close: LastClose | None, now: datetime) -> bool:
        return is_paused(last_close, now, timedelta(seconds=self._timeframe.seconds * self._params.stop_pause))

    def _entry(self, market: MarketView, last: Candle, latest: list[DetectedPattern]) -> list[Entry]:
        direction = signal(latest)
        if direction is None or not self._is_with_trend(direction, market):
            return []
        distance = self._params.stop_loss if direction is DirectionType.SHORT else -self._params.stop_loss
        reason = f"Breakout of {_names(latest)} confirmed at close {last.close}"
        return [Entry(market.market_id, direction, last.close * (1 + distance), reason)]

    def _is_with_trend(self, direction: DirectionType, market: MarketView) -> bool:
        hourly, params = market.candles.get(Timeframe.H1, ()), self._params
        return is_with_trend(direction, hourly, params.trend_hours) and is_trending(hourly, params.strength_hours, params.trend_strength)

    def _exit(self, position: OpenPosition, last: Candle, latest: list[DetectedPattern]) -> list[Exit]:
        if not self._is_take_profit_hit(position, last.close) or confirms(latest, position.direction):
            return []
        trend = _names(latest) if latest else "no pattern"
        return [Exit(position.position_id, f"Take profit reached at close {last.close}, trend not confirmed ({trend})")]

    def _is_take_profit_hit(self, position: OpenPosition, close: Decimal) -> bool:
        take_profit = self._params.take_profit
        if position.direction is DirectionType.LONG:
            return close >= position.entry_price * (1 + take_profit)
        return close <= position.entry_price * (1 - take_profit)


def build_pattern_strategy(params: StrategyParams, timeframe: Timeframe) -> PatternStrategy:
    """Factory for the registry: the parameters are already resolved and checked."""
    return PatternStrategy(PatternParams.from_params(params), timeframe)


def _needs(params: PatternParams, timeframe: Timeframe) -> tuple[CandleNeed, ...]:
    """The window on the run timeframe, plus the hourly candles of the trend filters (one need when both are 1h)."""
    hours = params.hourly_needed
    if hours == 0:
        return (CandleNeed(timeframe, params.window),)
    if timeframe is Timeframe.H1:
        return (CandleNeed(timeframe, max(params.window, hours)),)
    return CandleNeed(timeframe, params.window), CandleNeed(Timeframe.H1, hours)


def _names(patterns: list[DetectedPattern]) -> str:
    return ", ".join(sorted({pattern.pattern_type.value for pattern in patterns}))


_F, _I = ParamValueType.FRACTION, ParamValueType.INTEGER

PATTERN_SPEC = StrategySpec(
    name=NAME,
    params=(
        ParamSpec("stop_loss", _F, default="0.0175", minimum="0.001", maximum="0.2"),
        ParamSpec("take_profit", _F, default="0.0275", minimum="0.001", maximum="0.5"),
        ParamSpec("window", _I, default="72", minimum="20", maximum="500"),
        ParamSpec("look_back", _I, default="5", minimum="1", maximum="20"),
        ParamSpec("tolerance", _F, default="0.01", minimum="0", maximum="0.1"),
        ParamSpec("min_distance", _I, default="3", minimum="1", maximum="50"),
        ParamSpec("pennant_pole", _F, default="0.02", minimum="0", maximum="0.2"),
        ParamSpec("stop_pause", _I, default="12", minimum="0", maximum="500"),
        ParamSpec("trend_hours", _I, default="50", minimum="0", maximum="500"),
        ParamSpec("fresh_breakout", _I, default="1", minimum="0", maximum="50"),
        ParamSpec("trend_strength", _F, default="0.3", minimum="0", maximum="1"),
        ParamSpec("strength_hours", _I, default="40", minimum="0", maximum="500"),
    ),
    factory=build_pattern_strategy,
)
