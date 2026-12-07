from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.errors import DomainError
from app.core.models.enums import Timeframe
from app.core.models.value_models import Period, Symbol
from app.engine.execution.simulated.models.book_models import MarketSetup
from app.engine.interfaces import Strategy
from app.engine.market_data.series import CandleSeries
from app.engine.models.cycle_models import StrategySetup
from app.engine.models.decisions import CycleInput, Decision, Entry, Exit, LimitOrder, MarketOrder
from app.engine.models.enums import CloseReasonType, DirectionType, EventType, ExpiryType
from app.engine.models.market import Candle, CandleNeed, Funding
from app.engine.modes.backtest.interfaces import CandleHistory, RunWatcher
from app.engine.modes.backtest.models.backtest_models import BacktestMarket, BacktestPlan, BacktestProgress, BacktestStrategy
from app.engine.modes.backtest.runner import BacktestRunner
from app.engine.risk.models.risk_models import MarketRules, PortfolioLimits, StrategyLimits

T0 = datetime(2025, 3, 1, tzinfo=UTC)
SOL = Symbol("SOL", "USDT")
PERP, STRATEGY = 1, 7
NO_COSTS = MarketSetup(True, Decimal(0), Decimal(0), Decimal(0))
RULES = MarketRules(True, Decimal("0.1"), Decimal("0.1"))


def _minute(moment: datetime, price: str) -> Candle:
    value = Decimal(price)
    return Candle(SOL, moment, value, value, value, value, Decimal(1))


def _flat(start: datetime, minutes: int, price: str = "100") -> list[Candle]:
    return [_minute(start + timedelta(minutes=i), price) for i in range(minutes)]


class ListHistory(CandleHistory):
    def __init__(self, minutes: list[Candle], warmup: list[Candle] | None = None, funding: list[Funding] | None = None) -> None:
        self._minutes = minutes
        self._warmup = warmup or []
        self._funding = funding or []

    async def minutes(self, market_id: int, period: Period) -> list[Candle]:
        return [c for c in self._minutes if period.start <= c.open_time < period.end]

    async def warmup(self, market_id: int, timeframe: Timeframe, before: datetime, count: int) -> list[Candle]:
        return self._warmup[-count:]

    async def funding(self, market_id: int, period: Period) -> list[Funding]:
        return [f for f in self._funding if period.start <= f.time < period.end]


class Stopped(Exception):
    pass


class Control(RunWatcher):
    def __init__(self, *, is_stop_requested: bool = False) -> None:
        self.progress: list[BacktestProgress] = []
        self._is_stop_requested = is_stop_requested

    async def report_progress(self, progress: BacktestProgress) -> None:
        self.progress.append(progress)

    async def check_stop(self) -> None:
        if self._is_stop_requested:
            raise Stopped


class InAndOut(Strategy):
    """Buys at `entry_at`, sells at `exit_at`; needs two 5-minute candles."""

    name = "in_and_out"
    needs = (CandleNeed(Timeframe.M5, 2),)

    def __init__(self, entry_at: datetime, exit_at: datetime) -> None:
        self._entry_at, self._exit_at = entry_at, exit_at

    def decide(self, cycle: CycleInput) -> Decision:
        if cycle.now == self._entry_at:
            return Decision(entries=(Entry(PERP, DirectionType.LONG, Decimal(90), "test entry"),))
        if cycle.now == self._exit_at and cycle.positions:
            return Decision(exits=(Exit(cycle.positions[0].position_id, "test exit"),))
        return Decision()


def _plan(strategy: Strategy, hours: int = 2) -> BacktestPlan:
    limits = StrategyLimits(Decimal(1), daily_loss_limit=None)
    run_strategy = BacktestStrategy(StrategySetup(STRATEGY, (PERP,)), strategy, Timeframe.M5, Decimal(10000), limits)
    period = Period(T0, T0 + timedelta(hours=hours))
    return BacktestPlan(period, {PERP: BacktestMarket(SOL, NO_COSTS, RULES)}, (run_strategy,), PortfolioLimits())


def test_series_builds_longer_candles_from_minutes() -> None:
    series = CandleSeries(Timeframe.M5, 3, [])
    for i, price in enumerate(["10", "12", "9", "11", "10", "20"]):
        series.add_minute(_minute(T0 + timedelta(minutes=i), price))
    (five,) = series.closed(3)
    assert (five.open_time, five.open, five.high, five.low, five.close) == (T0, Decimal(10), Decimal(12), Decimal(9), Decimal(10))


async def test_trade_round_trip_with_events_and_equity() -> None:
    strategy = InAndOut(T0 + timedelta(minutes=10), T0 + timedelta(minutes=30))
    history = ListHistory(_flat(T0, 15) + _flat(T0 + timedelta(minutes=15), 105, "110"))
    result = await BacktestRunner(_plan(strategy), history, Control()).run()
    (trade,) = result.trades
    assert (trade.position.entry_price, trade.exit_price, trade.close_reason) == (Decimal(100), Decimal(110), CloseReasonType.SIGNAL)
    assert trade.net_pnl == Decimal(100)  # 1% of 10000 at a 10 stop distance = 10 units
    assert EventType.POSITION_CLOSED in [logged.event.event_type for logged in result.events]
    totals = [point for point in result.equity if point.run_strategy_id is None]
    assert totals[-1].equity == Decimal(10100)
    assert result.first_cycles[STRATEGY] == T0 + timedelta(minutes=10)  # two 5m candles needed


async def test_warmup_candles_let_the_strategy_start_at_once() -> None:
    warmup = [_minute(T0 - timedelta(minutes=10), "100"), _minute(T0 - timedelta(minutes=5), "100")]
    strategy = InAndOut(T0 + timedelta(minutes=5), T0 + timedelta(minutes=30))
    result = await BacktestRunner(_plan(strategy, hours=1), ListHistory(_flat(T0, 60), warmup), Control()).run()
    assert result.first_cycles[STRATEGY] == T0 + timedelta(minutes=5)
    assert len(result.trades) == 1


async def test_missing_minutes_are_counted_and_long_gaps_stop_the_run() -> None:
    strategy = InAndOut(T0, T0)
    minutes = [c for c in _flat(T0, 120) if not 30 <= c.open_time.minute < 40 or c.open_time.hour]
    result = await BacktestRunner(_plan(strategy), ListHistory(minutes), Control()).run()
    assert result.missing_minutes == {PERP: 10}
    with pytest.raises(DomainError):
        await BacktestRunner(_plan(strategy, hours=30), ListHistory(_flat(T0, 60)), Control()).run()


async def test_funding_is_paid_and_progress_reported() -> None:
    strategy = InAndOut(T0 + timedelta(minutes=10), T0 + timedelta(hours=2))
    funding = [Funding(SOL, T0 + timedelta(hours=1), Decimal("0.001"))]
    control = Control()
    result = await BacktestRunner(_plan(strategy), ListHistory(_flat(T0, 120), funding=funding), control).run()
    assert result.trades[0].position.funding == Decimal(1)  # 10 units x 100 x 0.001
    assert [p.label for p in control.progress] == ["2025-03-01"]


async def test_stop_request_ends_the_run() -> None:
    with pytest.raises(Stopped):
        await BacktestRunner(_plan(InAndOut(T0, T0)), ListHistory(_flat(T0, 120)), Control(is_stop_requested=True)).run()


class SameSignal(Strategy):
    """Gives the same long entry at every cycle, with a market or a limit order."""

    name = "same_signal"
    needs = (CandleNeed(Timeframe.M5, 1),)

    def __init__(self, order: MarketOrder | LimitOrder) -> None:
        self._order = order

    def decide(self, cycle: CycleInput) -> Decision:
        return Decision(entries=(Entry(PERP, DirectionType.LONG, Decimal(90), "same signal", self._order),))


@pytest.mark.parametrize(
    ("order", "reason"),
    [
        (MarketOrder(), "A position is already open on this market"),
        (LimitOrder(Decimal(95), timedelta(hours=1), ExpiryType.CANCEL), "An entry order is already waiting on this market"),
    ],
)
async def test_same_signal_again_is_blocked_with_both_order_types(order: MarketOrder | LimitOrder, reason: str) -> None:
    result = await BacktestRunner(_plan(SameSignal(order), hours=1), ListHistory(_flat(T0, 60)), Control()).run()
    blocked = {logged.event.reason for logged in result.events if logged.event.event_type == EventType.ENTRY_BLOCKED}
    sent = [logged for logged in result.events if logged.event.event_type == EventType.ORDER_SENT]
    assert blocked == {reason}
    assert len(sent) == 1
