"""What the backtest API returns: the list of runs and the report."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.core.models.enums import MarketType, Timeframe
from app.engine.models.enums import CloseReasonType, DirectionType, EventType
from app.modules.engine_runs.models.enums import RunStatus
from app.modules.strategies.models.enums import ParamValueType


class RunResponse(BaseModel):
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


class RunIdResponse(BaseModel):
    """The id of a run just created, e.g. by launching one again."""

    id: int


class CostsResponse(BaseModel):
    fees: Decimal
    funding: Decimal  # paid (+) or received (-)
    slippage: Decimal


class MetricsResponse(BaseModel):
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
    costs: CostsResponse


class StrategyReportResponse(BaseModel):
    run_strategy_id: int
    strategy: str
    timeframe: Timeframe
    market_ids: list[int]
    params: dict[str, str]  # every parameter the run used, defaults included, e.g. {"stop_loss": "0.0175"}
    metrics: MetricsResponse
    first_cycle: str | None  # first cycle after the warm-up (ISO time)


class EquityPointResponse(BaseModel):
    time: datetime
    equity: Decimal
    buy_hold: Decimal | None
    drawdown: Decimal  # fraction of the peak, positive


class TradeResponse(BaseModel):
    id: int
    run_strategy_id: int
    market_id: int
    direction: DirectionType
    quantity: Decimal
    leverage: Decimal
    entry_price: Decimal
    exit_price: Decimal | None
    stop_price: Decimal
    entry_reason: str
    close_reason: CloseReasonType | None
    opened_at: datetime
    closed_at: datetime | None
    fees: Decimal
    funding: Decimal
    slippage: Decimal
    net_pnl: Decimal | None


class EventResponse(BaseModel):
    id: int
    time: datetime
    event_type: EventType
    run_strategy_id: int | None
    market_id: int | None
    position_id: int | None
    reason: str
    details: dict[str, str]


class MarketNameResponse(BaseModel):
    id: int
    symbol: str
    market_type: MarketType


class CloseReasonResponse(BaseModel):
    """The trades that closed for one reason: e.g. 301 at the stop, none won, average move -1.9%."""

    close_reason: CloseReasonType
    trades: int
    wins: int
    net_pnl: Decimal
    average_move: Decimal  # price move in the trade direction, as a fraction of the entry price


class BlockedReasonResponse(BaseModel):
    """Entries that did not start for one reason, e.g. 4476 times the daily brake."""

    reason: str
    count: int


class StrategyConfigResponse(BaseModel):
    """One strategy as the run used it, in the shape of the launch form (fractions: 0.01 = 1%)."""

    strategy: str
    timeframe: Timeframe
    capital_share: Decimal
    risk_per_trade: Decimal
    leverage: Decimal
    daily_loss_limit: Decimal | None
    params: dict[str, str]
    market_ids: list[int]


class RunConfigResponse(BaseModel):
    """The settings a run used, in the shape of the launch form: shown in the report and used to launch again."""

    period_start: date | None
    period_end: date | None  # last day included
    starting_capital: Decimal
    currency: str
    cost_profile_id: int | None  # None when the profile no longer exists
    cost_profile_name: str
    maker_fee: Decimal
    taker_fee: Decimal
    default_slippage: Decimal
    slippage_multiplier: Decimal
    leverage_cap: Decimal
    daily_loss_limit: Decimal | None
    max_open_positions: int | None
    code_version: str
    strategies: list[StrategyConfigResponse]


class ReportResponse(BaseModel):
    run: RunResponse
    config: RunConfigResponse
    metrics: MetricsResponse | None  # None until the run has finished
    strategies: list[StrategyReportResponse]
    markets: list[MarketNameResponse]
    missing_minutes: dict[int, int]  # by market
    equity: list[EquityPointResponse]
    trades: list[TradeResponse]
    events: list[EventResponse]
    is_events_cut: bool  # True when the run has more events than the report lists
    close_reasons: list[CloseReasonResponse]  # closed trades grouped by why they closed
    blocked_reasons: list[BlockedReasonResponse]  # every blocked entry of the run, counted by reason


class StrategyParamResponse(BaseModel):
    """One parameter of a strategy, values as text: fractions like "0.0175" (1.75%), integers like "72"."""

    key: str
    value_type: ParamValueType
    default: str
    minimum: str
    maximum: str


class StrategySpecResponse(BaseModel):
    """A strategy the engine knows, with the parameters the launch form shows prefilled."""

    name: str
    params: list[StrategyParamResponse]
