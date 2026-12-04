"""The strategies the engine knows, by the name a run stores (`engine_run_strategies.strategy`).

Each strategy registers a factory that builds it from its parameters (and validates them). The pattern
strategy arrives with engine part 7; tests register their own.
"""

from collections.abc import Callable

from app.core.errors import ValidationError
from app.engine.contract.layers import Strategy

type StrategyFactory = Callable[[dict[str, str]], Strategy]

STRATEGIES: dict[str, StrategyFactory] = {}


def build_strategy(name: str, params: dict[str, str]) -> Strategy:
    """Raises ValidationError when no strategy has this name."""
    factory = STRATEGIES.get(name)
    if factory is None:
        raise ValidationError(f"Unknown strategy {name!r}", code="unknown_strategy", details={"strategy": name})
    return factory(params)
