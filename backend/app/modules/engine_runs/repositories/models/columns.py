"""Shapes of the JSON columns of the engine run tables. Decimal values are written as text, so the exact value survives the round trip."""

from typing import NotRequired, TypedDict

from app.modules.cost_profiles.repositories.models.columns import QuantityRule

StrategyParams = dict[str, str]  # parameters of one strategy, e.g. {"stop_loss": "0.02"}; each strategy validates its own
EventDetails = dict[str, str]  # numbers of one event as text, e.g. {"price": "91230.5"}; shapes per type come with the engine


class CostSnapshot(TypedDict):
    """Copy of a cost profile taken when the run starts: later edits of the profile do not change old runs."""

    profile_name: str
    market_type: str
    maker_fee: str
    taker_fee: str
    default_slippage: str
    slippages: dict[str, str]  # by coin, e.g. {"BTC": "0.0003"}
    quantity_rules: dict[str, QuantityRule]  # by coin, e.g. {"SOL": {"step": "0.01", "minimum": "0.1"}}


class RunSettings(TypedDict):
    """Run-wide settings: the slippage multiplier (2 = stress test), the leverage cap and the portfolio brakes (None = no brake)."""

    slippage_multiplier: str
    leverage_cap: str
    daily_loss_limit: str | None
    max_open_positions: int | None
    cost_profile_id: NotRequired[int]  # the profile the costs were copied from; runs saved before it was kept lack it


class RunDataNotes(TypedDict, total=False):
    """What the report must say about the data of a backtest. Keys are ids as text (JSON keys)."""

    missing_minutes: dict[str, int]  # by market: minutes with no candle in the period
    first_cycles: dict[str, str | None]  # by run strategy: first cycle after the warm-up (ISO time), None = never
