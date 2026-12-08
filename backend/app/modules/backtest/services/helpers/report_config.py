"""The settings a run used, put back in the shape of the launch form for the report."""

from datetime import timedelta
from decimal import Decimal

from app.modules.backtest.controllers.models.responses import RunConfigResponse, StrategyConfigResponse
from app.modules.backtest.services.models.report_models import RunRows

DAY = timedelta(days=1)


def run_config(rows: RunRows, cost_profile_id: int | None) -> RunConfigResponse:
    """The run snapshot as the launch form would send it; the costs come from the copy every strategy keeps.

    Args:
        rows: The run with its strategies and their markets.
        cost_profile_id: The profile the costs were copied from, None when it no longer exists.
    """
    run, settings = rows.run, rows.run.settings
    costs = rows.strategies[0].costs  # every strategy of a run keeps the same copy
    daily_loss_limit = settings["daily_loss_limit"]
    return RunConfigResponse(
        period_start=None if run.period_start is None else run.period_start.date(),
        period_end=None if run.period_end is None else (run.period_end - DAY).date(),  # saved as the start of the next day
        starting_capital=run.starting_capital,
        currency=run.currency,
        cost_profile_id=cost_profile_id,
        cost_profile_name=costs["profile_name"],
        maker_fee=Decimal(costs["maker_fee"]),
        taker_fee=Decimal(costs["taker_fee"]),
        default_slippage=Decimal(costs["default_slippage"]),
        slippage_multiplier=Decimal(settings["slippage_multiplier"]),
        leverage_cap=Decimal(settings["leverage_cap"]),
        daily_loss_limit=None if daily_loss_limit is None else Decimal(daily_loss_limit),
        max_open_positions=settings["max_open_positions"],
        code_version=run.code_version,
        strategies=[
            StrategyConfigResponse(
                strategy=item.strategy,
                timeframe=item.timeframe,
                capital_share=item.capital_share,
                risk_per_trade=item.risk_per_trade,
                leverage=item.leverage,
                daily_loss_limit=item.daily_loss_limit,
                params=item.params,
                market_ids=rows.market_ids[item.id],
            )
            for item in rows.strategies
        ],
    )
