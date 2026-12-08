"""PatternStrategy: follows the newest confirmed chart pattern on 5-minute candles."""

from decimal import Decimal

from app.core.models.enums import Timeframe
from app.engine.interfaces import Strategy
from app.engine.models.decisions import CycleInput, Decision, Entry, Exit, OpenPosition
from app.engine.models.enums import DirectionType
from app.engine.models.market import Candle, CandleNeed, MarketView
from app.modules.strategies.models.enums import ParamValueType
from app.modules.strategies.models.strategy_models import ParamSpec, StrategyParams, StrategySpec
from app.modules.strategies.pattern.helpers.pattern_detection import bars_of, confirmed_patterns, confirms, newest, signal
from app.modules.strategies.pattern.models.pattern_models import DetectedPattern, PatternParams

NAME = "pattern"


class PatternStrategy(Strategy):
    """Enters on the newest confirmed pattern; leaves at the take profit unless the newest patterns still agree.

    Bullish pattern -> long, bearish -> short, stop at `stop_loss` from the last close. While a position is open
    an opposite signal is ignored, as in the old code; the engine closes the position at the stop.
    """

    name = NAME

    def __init__(self, params: PatternParams) -> None:
        self._params = params
        self.needs = (CandleNeed(Timeframe.M5, params.window),)

    def decide(self, cycle: CycleInput) -> Decision:
        """Looks at the last 5-minute candles of every market and decides entries and exits.

        Args:
            cycle: The candles of each market and the open positions of the strategy.

        Returns:
            Entries for markets without a position, exits for positions at the take profit with the trend no longer confirmed.
        """
        positions = {position.market_id: position for position in cycle.positions}
        entries: list[Entry] = []
        exits: list[Exit] = []
        for market in cycle.markets:
            candles = market.candles.get(Timeframe.M5, ())
            if not candles:
                continue
            latest = newest(confirmed_patterns(bars_of(candles), self._params.detection))
            position = positions.get(market.market_id)
            if position is not None:
                exits += self._exit(position, candles[-1], latest)
            else:
                entries += self._entry(market, candles[-1], latest)
        return Decision(entries=tuple(entries), exits=tuple(exits))

    def _entry(self, market: MarketView, last: Candle, latest: list[DetectedPattern]) -> list[Entry]:
        direction = signal(latest)
        if direction is None:
            return []
        distance = self._params.stop_loss if direction is DirectionType.SHORT else -self._params.stop_loss
        reason = f"Breakout of {_names(latest)} confirmed at close {last.close}"
        return [Entry(market.market_id, direction, last.close * (1 + distance), reason)]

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


def build_pattern_strategy(params: StrategyParams) -> PatternStrategy:
    """Factory for the registry: the parameters are already resolved and checked."""
    return PatternStrategy(PatternParams.from_params(params))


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
    ),
    factory=build_pattern_strategy,
)
