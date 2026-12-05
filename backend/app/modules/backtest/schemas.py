"""Data of the backtest area that enters or leaves the API: the launch form, the list of runs and the report."""

from datetime import date, datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.types import MarketType, Timeframe
from app.engine.contract.events import EventKind
from app.modules.engine_runs.repositories.models.tables import CloseReason, CostProfile, PositionSide, RunStatus

MAX_SLIPPAGE_MULTIPLIER = 5  # x1 real, x2 or x3 to test a worse case


class StrategyIn(BaseModel):
    """One strategy of the launch form. Fractions, not percentages: 0.01 = 1%."""

    strategy: str = Field(min_length=1, max_length=100)
    timeframe: Timeframe
    capital_share: Decimal = Field(gt=0, le=1)
    risk_per_trade: Decimal = Field(gt=0, le=Decimal("0.1"))
    leverage: Decimal = Field(ge=1)
    daily_loss_limit: Decimal | None = Field(default=None, gt=0, le=1)
    params: dict[str, str] = Field(default_factory=dict)
    market_ids: list[int] = Field(min_length=1)


class BacktestIn(BaseModel):
    """The launch form: period (UTC days, end included), capital, costs and the portfolio brakes."""

    name: str = Field(min_length=1, max_length=200)
    period_start: date
    period_end: date
    starting_capital: Decimal = Field(gt=0)
    currency: str = Field(min_length=1, max_length=10)
    cost_profile_id: int
    slippage_multiplier: Decimal = Field(default=Decimal(1), ge=1, le=MAX_SLIPPAGE_MULTIPLIER)
    daily_loss_limit: Decimal | None = Field(default=None, gt=0, le=1)
    max_open_positions: int | None = Field(default=None, ge=1)
    strategies: list[StrategyIn] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.period_end < self.period_start:
            raise ValueError("period_end must not be before period_start")
        if sum(item.capital_share for item in self.strategies) > 1:
            raise ValueError("the capital shares of the strategies must not exceed 1")
        return self


class CostProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    market_type: MarketType
    maker_fee: Decimal
    taker_fee: Decimal
    default_slippage: Decimal
    slippages: dict[str, str]
    note: str | None

    @classmethod
    def from_profile(cls, profile: CostProfile) -> Self:
        return cls.model_validate(profile)


class RunOut(BaseModel):
    """One backtest in the list: status, progress of the job while it runs, and the result when finished."""

    id: int
    name: str
    status: RunStatus
    period_start: datetime | None
    period_end: datetime | None
    starting_capital: Decimal
    currency: str
    final_equity: Decimal | None
    strategies: list[str]  # e.g. ["pattern 5m"]
    slippage_multiplier: Decimal
    progress_done: int
    progress_total: int
    progress_label: str | None
    error: str | None
    created_at: datetime
    started_at: datetime | None
    ended_at: datetime | None


class CostsOut(BaseModel):
    fees: Decimal
    funding: Decimal  # paid (+) or received (-)
    slippage: Decimal


class MetricsOut(BaseModel):
    """Numbers of the report, recomputed every time it opens."""

    final_equity: Decimal
    net_pnl: Decimal
    total_return: Decimal  # fraction: 0.084 = +8.4%
    buy_hold_return: Decimal | None  # None when a run has no candles to compare with
    trades: int
    winning_trades: int
    win_rate: Decimal | None
    average_win: Decimal | None
    average_loss: Decimal | None
    profit_factor: Decimal | None  # None without losing trades
    max_drawdown: Decimal  # fraction of the peak, positive: 0.042 = -4.2%
    longest_recovery_hours: int | None  # longest time under a previous peak; None if never under
    liquidations: int
    costs: CostsOut


class StrategyReportOut(BaseModel):
    run_strategy_id: int
    strategy: str
    timeframe: Timeframe
    market_ids: list[int]
    metrics: MetricsOut
    first_cycle: str | None  # first cycle after the warm-up (ISO time)


class EquityPointOut(BaseModel):
    time: datetime
    equity: Decimal
    buy_hold: Decimal | None
    drawdown: Decimal  # fraction of the peak, positive


class TradeOut(BaseModel):
    id: int
    run_strategy_id: int
    market_id: int
    side: PositionSide
    quantity: Decimal
    leverage: Decimal
    entry_price: Decimal
    exit_price: Decimal | None
    stop_price: Decimal
    entry_reason: str
    close_reason: CloseReason | None
    opened_at: datetime
    closed_at: datetime | None
    fees: Decimal
    funding: Decimal
    slippage: Decimal
    net_pnl: Decimal | None


class EventOut(BaseModel):
    id: int
    time: datetime
    kind: EventKind
    run_strategy_id: int | None
    market_id: int | None
    position_id: int | None
    reason: str
    details: dict[str, str]


class MarketNameOut(BaseModel):
    id: int
    symbol: str
    market_type: MarketType


class ReportOut(BaseModel):
    run: RunOut
    metrics: MetricsOut | None  # None until the run has finished
    strategies: list[StrategyReportOut]
    markets: list[MarketNameOut]
    missing_minutes: dict[int, int]  # by market
    equity: list[EquityPointOut]
    trades: list[TradeOut]
    events: list[EventOut]
    is_events_cut: bool  # True when the run has more events than the report lists
