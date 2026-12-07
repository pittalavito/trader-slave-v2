from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.container import Container
from app.core.models.enums import MarketType, Timeframe
from app.engine.models.enums import DirectionType, EventType, OrderPurposeType, OrderSideType, OrderStatus, OrderType
from app.modules.cost_profiles.repositories.cost_profile_repository import CostProfileRepository
from app.modules.cost_profiles.repositories.models.tables import CostProfile
from app.modules.engine_runs.models.enums import RunStatus, RunType
from app.modules.engine_runs.repositories.equity_snapshot_repository import EquitySnapshotRepository
from app.modules.engine_runs.repositories.event_repository import EventRepository
from app.modules.engine_runs.repositories.models.columns import CostSnapshot
from app.modules.engine_runs.repositories.models.tables import (
    EngineEquitySnapshot,
    EngineEvent,
    EngineOrder,
    EnginePosition,
    EngineRun,
    EngineRunStrategy,
)
from app.modules.engine_runs.repositories.order_repository import OrderRepository
from app.modules.engine_runs.repositories.position_repository import PositionRepository
from app.modules.engine_runs.repositories.run_repository import RunRepository
from app.modules.engine_runs.repositories.run_strategy_market_repository import RunStrategyMarketRepository
from app.modules.engine_runs.repositories.run_strategy_repository import RunStrategyRepository
from app.modules.market.repositories.models.tables import Market

T0 = datetime(2025, 3, 1, 10, 0, tzinfo=UTC)
COSTS = CostSnapshot(
    profile_name="Binance perpetual",
    market_type="perpetual",
    maker_fee="0.0002",
    taker_fee="0.0005",
    default_slippage="0.0005",
    slippages={"BTC": "0.0003"},
    quantity_rules={"BTC": {"step": "0.0001", "minimum": "0.0001"}},
)


async def _market(session: AsyncSession, symbol: str = "BTC/USDT") -> Market:
    market = Market(source="binance", market_type=MarketType.PERPETUAL, symbol=symbol, base_asset=symbol.split("/")[0])
    session.add(market)
    await session.flush()
    return market


async def _run_with_strategy(session: AsyncSession) -> tuple[EngineRun, EngineRunStrategy]:
    run = EngineRun(
        run_type=RunType.BACKTEST,
        name="Pattern 12 months",
        starting_capital=Decimal("10000"),
        currency="USDT",
        period_start=T0,
        period_end=datetime(2026, 3, 1, tzinfo=UTC),
        code_version="abc1234",
        settings={"slippage_multiplier": "1", "leverage_cap": "3", "daily_loss_limit": None, "max_open_positions": None},
    )
    session.add(run)
    await session.flush()
    strategy = EngineRunStrategy(
        run_id=run.id,
        strategy="pattern",
        timeframe=Timeframe.M5,
        capital_share=Decimal("1"),
        params={"stop_loss": "0.02", "take_profit": "0.04"},
        risk_per_trade=Decimal("0.01"),
        leverage=Decimal("3"),
        costs=COSTS,
    )
    session.add(strategy)
    await session.flush()
    return run, strategy


def _position(run: EngineRun, strategy: EngineRunStrategy, market: Market) -> EnginePosition:
    return EnginePosition(
        run_id=run.id,
        run_strategy_id=strategy.id,
        market_id=market.id,
        direction=DirectionType.SHORT,
        quantity=Decimal("0.05"),
        entry_price=Decimal("91230.5"),
        leverage=Decimal("2"),
        margin=Decimal("2280.76"),
        liquidation_price=Decimal("136000"),
        stop_price=Decimal("93055.11"),
        highest_price=Decimal("91230.5"),
        lowest_price=Decimal("91230.5"),
        entry_reason="double top on 5m",
        opened_at=T0,
    )


def _order(run: EngineRun, strategy: EngineRunStrategy, market: Market, position: EnginePosition) -> EngineOrder:
    return EngineOrder(
        run_id=run.id,
        run_strategy_id=strategy.id,
        market_id=market.id,
        position_id=position.id,
        purpose=OrderPurposeType.STOP,
        side=OrderSideType.BUY,
        order_type=OrderType.STOP,
        quantity=Decimal("0.05"),
        stop_price=Decimal("93055.11"),
        placed_at=T0,
    )


async def test_run_round_trip_keeps_defaults_and_json(container: Container) -> None:
    async with container.session_factory() as session:
        run, _ = await _run_with_strategy(session)
        await session.commit()
        stored = await RunRepository(session).get_one(run.id)
        strategies = await RunStrategyRepository(session).of_run(run.id)
    assert stored.status == RunStatus.QUEUED
    assert stored.portfolio_id is None
    assert [s.costs for s in strategies] == [COSTS]
    assert strategies[0].params["stop_loss"] == "0.02"


async def test_strategy_markets_must_exist(container: Container) -> None:
    async with container.session_factory() as session:
        _, strategy = await _run_with_strategy(session)
        market = await _market(session)
        markets = RunStrategyMarketRepository(session)
        markets.add_markets(strategy.id, [market.id])
        await session.commit()
        assert await markets.market_ids(strategy.id) == [market.id]

        markets.add_markets(strategy.id, [9999])
        with pytest.raises(IntegrityError):
            await session.commit()


async def test_open_positions_and_waiting_orders(container: Container) -> None:
    async with container.session_factory() as session:
        run, strategy = await _run_with_strategy(session)
        market = await _market(session)
        position = _position(run, strategy, market)
        session.add(position)
        await session.flush()
        filled = _order(run, strategy, market, position)
        filled.status = OrderStatus.FILLED
        waiting = _order(run, strategy, market, position)
        session.add_all([filled, waiting])
        await session.commit()

        open_positions = await PositionRepository(session).open_positions(run.id)
        waiting_orders = await OrderRepository(session).waiting(run.id)
    assert [p.id for p in open_positions] == [position.id]
    assert open_positions[0].net_pnl is None
    assert [o.id for o in waiting_orders] == [waiting.id]


async def test_events_in_time_order(container: Container) -> None:
    async with container.session_factory() as session:
        run, strategy = await _run_with_strategy(session)
        later = EngineEvent(
            run_id=run.id, run_strategy_id=strategy.id, time=datetime(2025, 3, 2, tzinfo=UTC), event_type=EventType.SIGNAL, reason="b"
        )
        brake = EngineEvent(
            run_id=run.id, time=T0, event_type=EventType.BRAKE_TRIGGERED, reason="portfolio daily loss", details={"loss": "-0.031"}
        )
        session.add_all([later, brake])
        await session.commit()
        events = await EventRepository(session).of_run(run.id, limit=10)
    assert [e.event_type for e in events] == [EventType.BRAKE_TRIGGERED, EventType.SIGNAL]
    assert events[0].run_strategy_id is None


async def test_equity_series_per_strategy_and_total(container: Container) -> None:
    async with container.session_factory() as session:
        run, strategy = await _run_with_strategy(session)
        values = {"equity": Decimal("10000"), "cash": Decimal("10000"), "unrealized_pnl": Decimal(0), "open_positions": 0}
        session.add_all(
            [
                EngineEquitySnapshot(run_id=run.id, run_strategy_id=strategy.id, time=T0, **values),
                EngineEquitySnapshot(run_id=run.id, run_strategy_id=None, time=T0, **values),
            ]
        )
        await session.commit()
        snapshots = EquitySnapshotRepository(session)
        assert len(await snapshots.series(run.id, strategy.id)) == 1
        total = await snapshots.series(run.id, None)
    assert [s.run_strategy_id for s in total] == [None]


async def test_deleting_a_run_deletes_everything_in_it(container: Container) -> None:
    async with container.session_factory() as session:
        run, strategy = await _run_with_strategy(session)
        market = await _market(session)
        position = _position(run, strategy, market)
        session.add(position)
        await session.flush()
        session.add(_order(run, strategy, market, position))
        session.add(EngineEvent(run_id=run.id, position_id=position.id, time=T0, event_type=EventType.POSITION_CLOSED, reason="stop"))
        await session.commit()

        await RunRepository(session).delete(run.id)
        await session.commit()
        for model in (EngineRunStrategy, EnginePosition, EngineOrder, EngineEvent):
            assert await session.scalar(select(model).limit(1)) is None
        assert await session.get(Market, market.id) is not None


async def test_cost_profile_names_are_unique(container: Container) -> None:
    async with container.session_factory() as session:
        profiles = CostProfileRepository(session)
        for _ in range(2):
            profiles.add(
                CostProfile(
                    name="Kraken perpetual",
                    market_type=MarketType.PERPETUAL,
                    maker_fee=Decimal("0.0002"),
                    taker_fee=Decimal("0.0005"),
                    default_slippage=Decimal("0.0005"),
                )
            )
        with pytest.raises(IntegrityError):
            await session.commit()
