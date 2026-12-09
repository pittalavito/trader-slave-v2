"""The strategies the engine knows, by the name a run stores (`engine_run_strategies.strategy`).

Each strategy registers its `StrategySpec`; tests register their own. The registry fills in the defaults and
checks every value against the declared range, so a strategy always receives complete, valid parameters.
"""

from decimal import Decimal, InvalidOperation

from app.core.errors import ValidationError
from app.core.models.enums import Timeframe
from app.engine.interfaces import Strategy
from app.modules.strategies.models.enums import ParamValueType
from app.modules.strategies.models.strategy_models import ParamSpec, StrategyParams, StrategySpec
from app.modules.strategies.pattern.pattern_strategy import PATTERN_SPEC

STRATEGIES: dict[str, StrategySpec] = {PATTERN_SPEC.name: PATTERN_SPEC}


def spec_of(name: str) -> StrategySpec:
    """Raises ValidationError when no strategy has this name."""
    spec = STRATEGIES.get(name)
    if spec is None:
        raise ValidationError(f"Unknown strategy {name!r}", code="unknown_strategy", details={"strategy": name})
    return spec


def resolve_params(name: str, params: StrategyParams) -> StrategyParams:
    """Every parameter of the strategy: the given values, checked, and the defaults for the others.

    Raises:
        ValidationError: Unknown strategy, unknown parameter, or a value that is not a number of the right kind or is out of range.
    """
    spec = spec_of(name)
    known = {param.key for param in spec.params}
    unknown = sorted(set(params) - known)
    if unknown:
        raise ValidationError("Unknown strategy parameters", code="invalid_strategy_param", details={"params": unknown})
    return {param.key: _checked(param, params.get(param.key, param.default)) for param in spec.params}


def build_strategy(name: str, params: StrategyParams, timeframe: Timeframe) -> Strategy:
    """Builds the strategy for the run timeframe with its resolved parameters; raises ValidationError like `resolve_params`."""
    return spec_of(name).factory(resolve_params(name, params), timeframe)


def _checked(param: ParamSpec, raw: str) -> str:
    try:
        value = Decimal(raw.strip())
    except InvalidOperation:
        value = Decimal("NaN")
    is_kind_ok = value.is_finite() and (param.value_type is ParamValueType.FRACTION or value == value.to_integral_value())
    if not is_kind_ok or not Decimal(param.minimum) <= value <= Decimal(param.maximum):
        details = {"param": param.key, "value": raw, "minimum": param.minimum, "maximum": param.maximum}
        raise ValidationError(f"Invalid value for {param.key}", code="invalid_strategy_param", details=details)
    return str(value) if param.value_type is ParamValueType.FRACTION else str(int(value))
