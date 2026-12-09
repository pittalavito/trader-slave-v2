from collections.abc import Iterator
from decimal import Decimal
from typing import Any

import pytest
from httpx import AsyncClient

from app.core.container import Container
from app.core.models.enums import MarketType, RoleType
from app.engine.models.enums import EventType
from app.modules.backtest.services.backtest_service import BacktestService
from app.modules.cost_profiles.repositories.models.tables import CostProfile
from app.modules.engine_runs.repositories.models.tables import EngineEvent
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.models.tables import Market
from app.modules.strategies import registry
from app.modules.strategies.models.strategy_models import StrategySpec
from tests.test_backtest_service import T0, BuyThenSell, Control, _minute
from tests.test_market_import_run import _login_as


@pytest.fixture(autouse=True)
def registered_strategy() -> Iterator[None]:
    registry.STRATEGIES["buy_then_sell"] = StrategySpec("buy_then_sell", (), lambda params, timeframe: BuyThenSell())
    yield
    registry.STRATEGIES.pop("buy_then_sell")


async def _setup(container: Container) -> tuple[int, int]:
    """A perpetual SOL market with two hours of candles (100, then 110 from minute 20) and a cost profile."""
    async with container.session_factory.begin() as session:
        market = Market(source="binance", market_type=MarketType.PERPETUAL, symbol="SOL/USDT", base_asset="SOL")
        profile = CostProfile(
            name="Test perpetual",
            market_type=MarketType.PERPETUAL,
            maker_fee=Decimal(0),
            taker_fee=Decimal(0),
            default_slippage=Decimal(0),
            quantity_rules={"SOL": {"step": "0.1", "minimum": "0.1"}},
        )
        session.add_all([market, profile])
        await session.flush()
        await CandleRepository(session).upsert(market.id, [_minute(i, "100" if i < 20 else "110") for i in range(120)])
        return market.id, profile.id


def _form(market_id: int, profile_id: int, **changes: Any) -> dict[str, Any]:
    strategy = {"strategy": "buy_then_sell", "timeframe": "5m", "capital_share": "1", "risk_per_trade": "0.01", "leverage": "1"}
    form = {
        "name": "Test",
        "period_start": "2025-03-01",
        "period_end": "2025-03-01",
        "starting_capital": "10000",
        "currency": "USDT",
        "cost_profile_id": profile_id,
        "slippage_multiplier": "2",
        "max_open_positions": 5,
        "strategies": [{**strategy, "market_ids": [market_id], **changes}],
    }
    return form


async def test_launch_run_and_report(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    market_id, profile_id = await _setup(container)

    created = await client.post("/backtest/runs", json=_form(market_id, profile_id))
    assert created.status_code == 201
    report = created.json()
    run_id = report["run"]["id"]
    assert (report["run"]["status"], report["metrics"], report["run"]["slippage_multiplier"]) == ("queued", None, "2")

    await BacktestService(container.session_factory, container.clock).run(run_id, Control())
    report = (await client.get(f"/backtest/runs/{run_id}")).json()
    assert report["run"]["status"] == "finished"
    (trade,) = report["trades"]
    assert (trade["entry_price"], trade["exit_price"], trade["entry_reason"]) == ("100", "110", "buy")
    metrics = report["metrics"]
    assert (metrics["trades"], metrics["winning_trades"], Decimal(metrics["net_pnl"])) == (1, 1, Decimal(100))
    assert report["strategies"][0]["metrics"]["trades"] == 1
    assert report["strategies"][0]["params"] == {}
    assert any(event["position_id"] == trade["id"] for event in report["events"])
    (by_close,) = report["close_reasons"]
    assert (by_close["close_reason"], by_close["trades"], by_close["wins"], Decimal(by_close["average_move"])) == (
        "signal",
        1,
        1,
        Decimal("0.1"),
    )
    await _add_blocked(container, run_id, ["Daily brake", "Daily brake", "Quantity below the market minimum"])
    blocked = (await client.get(f"/backtest/runs/{run_id}")).json()["blocked_reasons"]
    assert blocked == [{"reason": "Daily brake", "count": 2}, {"reason": "Quantity below the market minimum", "count": 1}]
    listed = (await client.get("/backtest/runs")).json()
    assert [(item["id"], Decimal(item["final_equity"])) for item in listed] == [(run_id, Decimal(10100))]


async def _add_blocked(container: Container, run_id: int, reasons: list[str]) -> None:
    async with container.session_factory.begin() as session:
        for reason in reasons:
            session.add(EngineEvent(run_id=run_id, time=T0, event_type=EventType.ENTRY_BLOCKED, reason=reason))


async def test_stop_a_waiting_run_then_delete_it(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    run_id = (await client.post("/backtest/runs", json=_form(*await _setup(container)))).json()["run"]["id"]

    assert (await client.delete(f"/backtest/runs/{run_id}")).json()["error"]["code"] == "run_active"
    stopped = await client.post(f"/backtest/runs/{run_id}/stop")
    assert stopped.json()["run"]["status"] == "stopped"
    assert (await client.delete(f"/backtest/runs/{run_id}")).status_code == 204
    assert (await client.get(f"/backtest/runs/{run_id}")).status_code == 404


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"leverage": "4"}, "leverage_out_of_range"),
        ({"strategy": "missing"}, "unknown_strategy"),
        ({"strategy": "pattern", "params": {"window": "5"}}, "invalid_strategy_param"),
    ],
)
async def test_launch_refuses_bad_strategies(container: Container, client: AsyncClient, changes: dict[str, object], code: str) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    market_id, profile_id = await _setup(container)
    response = await client.post("/backtest/runs", json=_form(market_id, profile_id, **changes))
    assert response.json()["error"]["code"] == code


async def test_launch_saves_every_strategy_param(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    form = _form(*await _setup(container), strategy="pattern", params={"stop_loss": "0.02"})
    run_id = (await client.post("/backtest/runs", json=form)).json()["run"]["id"]
    params = (await client.get(f"/backtest/runs/{run_id}")).json()["strategies"][0]["params"]
    assert params["stop_loss"] == "0.02" and params["window"] == "72" and len(params) == 12


async def test_strategies_for_the_form(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    strategies = {item["name"]: item for item in (await client.get("/backtest/strategies")).json()}
    assert strategies["buy_then_sell"]["params"] == []
    assert {"key": "stop_loss", "value_type": "fraction", "default": "0.0175", "minimum": "0.001", "maximum": "0.2"} in strategies[
        "pattern"
    ]["params"]


async def test_only_the_admin_sees_backtests(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.USER)
    assert (await client.get("/backtest/runs")).status_code == 403
