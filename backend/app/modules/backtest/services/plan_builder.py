"""Builds the backtest plan from a stored run: strategies, markets, costs and limits from its snapshot."""

from dataclasses import dataclass
from decimal import Decimal

from app.core.errors import ValidationError
from app.core.types import MarketType, Period, Symbol
from app.engine.cycle import StrategySetup
from app.engine.execution.simulated.records import MarketSetup
from app.engine.modes.backtest.plan import BacktestMarket, BacktestPlan, BacktestStrategy
from app.engine.risk.limits import MarketRules, PortfolioLimits, StrategyLimits
from app.modules.engine_runs.repositories.models.tables import CostSnapshot, EngineRun, EngineRunStrategy
from app.modules.market.repositories.models.tables import Market
from app.modules.strategies.registry import build_strategy


@dataclass(frozen=True, slots=True)
class StoredRun:
    """A run as read from the tables: the run, its strategies in order, the markets of each and the market rows."""

    run: EngineRun
    strategies: list[EngineRunStrategy]
    market_ids: dict[int, list[int]]  # by run strategy
    markets: dict[int, Market]


def build_plan(stored: StoredRun) -> BacktestPlan:
    """Raises ValidationError when the run cannot be a backtest (no period, unknown strategy, missing costs)."""
    run = stored.run
    if run.period_start is None or run.period_end is None:
        raise ValidationError("A backtest needs a period", code="backtest_without_period")
    settings = run.settings
    portfolio = PortfolioLimits(
        leverage_cap=Decimal(settings["leverage_cap"]),
        daily_loss_limit=_optional(settings["daily_loss_limit"]),
        max_open_positions=settings["max_open_positions"],
    )
    strategies = tuple(_strategy(run, row, stored.market_ids[row.id]) for row in stored.strategies)
    markets = _markets(stored, Decimal(settings["slippage_multiplier"]))
    return BacktestPlan(Period(run.period_start, run.period_end), markets, strategies, portfolio)


def _strategy(run: EngineRun, row: EngineRunStrategy, market_ids: list[int]) -> BacktestStrategy:
    limits = StrategyLimits(row.leverage, row.risk_per_trade, row.daily_loss_limit)
    setup = StrategySetup(row.id, tuple(market_ids))
    return BacktestStrategy(
        setup, build_strategy(row.strategy, row.params), row.timeframe, run.starting_capital * row.capital_share, limits
    )


def _markets(stored: StoredRun, slippage_multiplier: Decimal) -> dict[int, BacktestMarket]:
    """Costs of each market from the snapshot of the strategies trading it, which must agree."""
    costs_by_market: dict[int, CostSnapshot] = {}
    for row in stored.strategies:
        for market_id in stored.market_ids[row.id]:
            if costs_by_market.setdefault(market_id, row.costs) != row.costs:
                raise ValidationError("Strategies of one run trade the same market with different costs", code="market_costs_differ")
    return {m: _market(stored.markets[m], costs, slippage_multiplier) for m, costs in costs_by_market.items()}


def _market(market: Market, costs: CostSnapshot, slippage_multiplier: Decimal) -> BacktestMarket:
    coin = market.base_asset
    rule = costs["quantity_rules"].get(coin)
    if rule is None:
        raise ValidationError(f"No quantity step and minimum for {coin} in the cost profile", code="missing_quantity_rule")
    is_perpetual = market.market_type == MarketType.PERPETUAL
    slippage = Decimal(costs["slippages"].get(coin, costs["default_slippage"])) * slippage_multiplier
    setup = MarketSetup(is_perpetual, Decimal(costs["maker_fee"]), Decimal(costs["taker_fee"]), slippage)
    rules = MarketRules(is_perpetual, Decimal(rule["step"]), Decimal(rule["minimum"]))
    return BacktestMarket(Symbol.parse(market.symbol), setup, rules)


def _optional(value: str | None) -> Decimal | None:
    return None if value is None else Decimal(value)
