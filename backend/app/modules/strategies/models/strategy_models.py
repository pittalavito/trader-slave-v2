"""What a strategy declares about itself: its name, its parameters with defaults and limits, and how to build it."""

from collections.abc import Callable
from dataclasses import dataclass

from app.core.models.enums import Timeframe
from app.engine.interfaces import Strategy
from app.modules.strategies.models.enums import ParamValueType

type StrategyParams = dict[str, str]  # values as text, e.g. {"stop_loss": "0.0175"}: exact, and stored as is in the run
type StrategyFactory = Callable[[StrategyParams, Timeframe], Strategy]  # the run timeframe: when the strategy decides


@dataclass(frozen=True, slots=True)
class ParamSpec:
    """One parameter: its key, how it is written, the default and the accepted range (both included)."""

    key: str
    value_type: ParamValueType
    default: str
    minimum: str
    maximum: str


@dataclass(frozen=True, slots=True)
class StrategySpec:
    """A strategy as the registry knows it. `factory` receives every parameter, defaults already filled in, and the run timeframe."""

    name: str
    params: tuple[ParamSpec, ...]
    factory: StrategyFactory
