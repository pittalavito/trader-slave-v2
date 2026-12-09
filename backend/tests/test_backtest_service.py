from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.container import Container
from app.core.models.enums import MarketType, Timeframe
from app.core.models.value_models import Symbol
from app.core.queue import Progress, StopRequested
from app.engine.interfaces import Strategy
from app.engine.models.decisions import CycleInput, Decision, Entry, Exit
from app.engine.models.enums import DirectionType
from app.engine.models.market import Candle, CandleNeed
from app.modules.backtest.services.backtest_service import BacktestService
from app.modules.engine_runs.models.enums import RunStatus, RunType
from app.modules.engine_runs.repositories.event_repository import EventRepository
from app.modules.engine_runs.repositories.models.columns import CostSnapshot
from app.modules.engine_runs.repositories.models.tables import EngineRun, EngineRunStrategy
from app.modules.engine_runs.repositories.position_repository import PositionRepository
from app.modules.engine_runs.repositories.run_repository import RunRepository
from app.modules.engine_runs.repositories.run_strategy_market_repository import RunStrategyMarketRepository
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.models.tables import Market
from app.modules.strategies import registry
from app.modules.strategies.models.strategy_models import StrategySpec

T0 = datetime(2025, 3, 1, tzinfo=UTC)
SOL = Symbol("SOL", "USDT")
COSTS = CostSnapshot(
    profile_name="Test perpetual",
    market_type="perpetual",
    maker_fee="0",
    taker_fee="0",
    default_slippage="0",
    slippages={},
    quantity_rules={"SOL": {"step": "0.1", "minimum": "0.1"}},
)


class BuyThenSell(Strategy):
    name = "buy_then_sell"
    needs = (CandleNeed(Timeframe.M5, 1),)

    def decide(self, cycle: CycleInput) -> Decision:
        market = cycle.markets[0]
        if cycle.now == T0 + timedelta(minutes=10):
            return Decision(entries=(Entry(market.market_id, DirectionType.LONG, Decimal(90), "buy"),))
        if cycle.now == T0 + timedelta(minutes=40) and cycle.positions:
            return Decision(exits=(Exit(cycle.positions[0].position_id, "sell"),))
        return Decision()


class Control:
    def __init__(self, *, is_stop_requested: bool = False) -> None:
        self._is_stop_requested = is_stop_requested

    async def report_progress(self, progress: Progress) -> None:
        return None

    async def check_stop(self) -> None:
        if self._is_stop_requested:
            raise StopRequested


@pytest.fixture(autouse=True)
def registered_strategy() -> Iterator[None]:
    registry.STRATEGIES["buy_then_sell"] = StrategySpec("buy_then_sell", (), lambda params, timeframe: BuyThenSell())
    yield
    registry.STRATEGIES.pop("buy_then_sell")


async def _stored_run(container: Container, costs: CostSnapshot = COSTS) -> int:
    async with container.session_factory.begin() as session:
        market = Market(source="binance", market_type=MarketType.PERPETUAL, symbol="SOL/USDT", base_asset="SOL")
        session.add(market)
        await session.flush()
        minutes = [_minute(i, "100" if i < 20 else "110") for i in range(120)]
        await CandleRepository(session).upsert(market.id, minutes)
        run = EngineRun(
            run_type=RunType.BACKTEST,
            name="Test",
            starting_capital=Decimal(10000),
            currency="USDT",
            period_start=T0,
            period_end=T0 + timedelta(hours=2),
            code_version="test",
            settings={"slippage_multiplier": "1", "leverage_cap": "3", "daily_loss_limit": None, "max_open_positions": 5},
        )
        session.add(run)
        await session.flush()
        strategy = EngineRunStrategy(
            run_id=run.id,
            strategy="buy_then_sell",
            timeframe=Timeframe.M5,
            capital_share=Decimal(1),
            risk_per_trade=Decimal("0.01"),
            leverage=Decimal(1),
            costs=costs,
        )
        session.add(strategy)
        await session.flush()
        RunStrategyMarketRepository(session).add_markets(strategy.id, [market.id])
        return run.id


def _minute(index: int, price: str) -> Candle:
    value = Decimal(price)
    return Candle(SOL, T0 + timedelta(minutes=index), value, value, value, value, Decimal(1))


async def _run(container: Container, run_id: int, control: Control | None = None) -> EngineRun:
    await BacktestService(container.session_factory, container.clock).run(run_id, control or Control())
    async with container.session_factory() as session:
        return await RunRepository(session).get_one(run_id)


async def test_backtest_saves_positions_events_and_equity(container: Container) -> None:
    run = await _run(container, await _stored_run(container))
    assert (run.status, run.error) == (RunStatus.FINISHED, None)
    assert run.data_notes["missing_minutes"] == {"1": 0}
    async with container.session_factory() as session:
        (position,) = await PositionRepository(session).find_all(run_id=run.id)
        events = await EventRepository(session).of_run(run.id, 100)
    assert (position.entry_price, position.exit_price, position.net_pnl) == (Decimal(100), Decimal(110), Decimal(100))
    assert any(event.position_id == position.id for event in events)


async def test_invalid_run_fails_with_the_reason(container: Container) -> None:
    run_id = await _stored_run(container, CostSnapshot(**{**COSTS, "quantity_rules": {}}))
    run = await _run(container, run_id)
    assert run.status is RunStatus.FAILED
    assert run.error == "No quantity step and minimum for SOL in the cost profile"


async def test_stopped_run_saves_nothing(container: Container) -> None:
    run_id = await _stored_run(container)
    with pytest.raises(StopRequested):
        await _run(container, run_id, Control(is_stop_requested=True))
    async with container.session_factory() as session:
        run = await RunRepository(session).get_one(run_id)
        assert (run.status, run.error) == (RunStatus.STOPPED, "Stopped by a person")
        assert await PositionRepository(session).count(run_id=run_id) == 0
