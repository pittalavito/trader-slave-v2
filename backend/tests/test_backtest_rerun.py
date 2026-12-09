from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy import select, update

from app.core.container import Container
from app.core.models.enums import RoleType
from app.modules.cost_profiles.repositories.models.tables import CostProfile
from app.modules.engine_runs.repositories.models.tables import EngineRun, EngineRunStrategy
from tests.test_backtest_api import _form, _setup, registered_strategy  # noqa: F401  (the fixture registers buy_then_sell)
from tests.test_market_import_run import _login_as


async def test_report_shows_the_run_config(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    market_id, profile_id = await _setup(container)
    config = (await client.post("/backtest/runs", json=_form(market_id, profile_id))).json()["config"]
    assert (config["period_start"], config["period_end"], config["cost_profile_id"]) == ("2025-03-01", "2025-03-01", profile_id)
    assert (config["cost_profile_name"], config["slippage_multiplier"], config["max_open_positions"]) == ("Test perpetual", "2", 5)
    (strategy,) = config["strategies"]
    assert (strategy["strategy"], strategy["timeframe"], strategy["market_ids"], Decimal(strategy["risk_per_trade"])) == (
        "buy_then_sell",
        "5m",
        [market_id],
        Decimal("0.01"),
    )


async def test_old_run_finds_its_profile_by_name(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    market_id, profile_id = await _setup(container)
    run_id = (await client.post("/backtest/runs", json=_form(market_id, profile_id))).json()["run"]["id"]
    async with container.session_factory.begin() as session:
        run = await session.get_one(EngineRun, run_id)
        run.settings = {key: value for key, value in run.settings.items() if key != "cost_profile_id"}  # type: ignore[assignment]
    assert (await client.get(f"/backtest/runs/{run_id}")).json()["config"]["cost_profile_id"] == profile_id


async def test_rerun_keeps_the_cost_copy(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    market_id, profile_id = await _setup(container)
    run_id = (await client.post("/backtest/runs", json=_form(market_id, profile_id))).json()["run"]["id"]
    async with container.session_factory.begin() as session:
        await session.execute(update(CostProfile).where(CostProfile.id == profile_id).values(taker_fee=Decimal("0.5")))

    created = await client.post(f"/backtest/runs/{run_id}/rerun", json={"name": "Test again"})
    assert created.status_code == 201
    new_id = created.json()["id"]
    report = (await client.get(f"/backtest/runs/{new_id}")).json()
    old = (await client.get(f"/backtest/runs/{run_id}")).json()
    assert (report["run"]["name"], report["run"]["status"], report["config"]["taker_fee"]) == ("Test again", "queued", "0")
    assert {**report["config"], "code_version": ""} == {**old["config"], "code_version": ""}
    assert (await client.post("/backtest/runs/999/rerun", json={"name": "x"})).status_code == 404


async def test_rerun_saves_the_parameters_added_since(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    form = _form(*await _setup(container), strategy="pattern")
    run_id = (await client.post("/backtest/runs", json=form)).json()["run"]["id"]
    async with container.session_factory.begin() as session:
        (row,) = (await session.execute(select(EngineRunStrategy).where(EngineRunStrategy.run_id == run_id))).scalars()
        row.params = {key: value for key, value in row.params.items() if key != "trend_hours"}  # as a run saved before it existed
    new_id = (await client.post(f"/backtest/runs/{run_id}/rerun", json={"name": "Again"})).json()["id"]
    params = (await client.get(f"/backtest/runs/{new_id}")).json()["config"]["strategies"][0]["params"]
    assert params["trend_hours"] == "50"
