"""Safe path of the market history: short import queue, lock of the checked history, update after it."""

from datetime import UTC, date, datetime

from httpx import AsyncClient
from sqlalchemy import select

from app.core.clock import SimulatedClock
from app.core.container import Container
from app.core.models.enums import MarketType, RoleType
from app.core.models.value_models import Symbol
from app.modules.market.repositories.models.tables import CandleRecord, Market
from app.modules.market.services.import_service import ImportService
from tests.test_market_import import FakeSource
from tests.test_market_import_run import IMPORT, RecordingControl, _login_as, _runner

BTC = Symbol("BTC", "USDT")
JAN, FEB, MAR = (datetime(2026, month, 1, tzinfo=UTC) for month in (1, 2, 3))
BTC_SPOT = {"coins": ["BTC"], "market_types": ["spot"], "since": "2026-01-01"}


async def _import_btc_spot(container: Container, clock: SimulatedClock) -> int:
    """BTC spot with one candle on Jan 1, Feb 1 and Mar 1 (two gaps in between); returns the market id."""
    await _runner(container, clock).run([(BTC, MarketType.SPOT)], date(2026, 1, 1), RecordingControl())
    return await _only_market_id(container)


async def _only_market_id(container: Container) -> int:
    async with container.session_factory() as session:
        market_id: int | None = await session.scalar(select(Market.id))
    assert market_id is not None
    return market_id


async def _keep_all_anomalies(client: AsyncClient, market_id: int) -> None:
    page = (await client.get(f"/market/{market_id}/anomalies")).json()
    for anomaly in page["items"]:
        assert (await client.post(f"/market/anomalies/{anomaly['id']}/keep", json={})).status_code == 200


async def _lock(container: Container, market_id: int, until: datetime) -> None:
    async with container.session_factory.begin() as session:
        market = await session.get_one(Market, market_id)
        market.locked_until = until


async def test_import_never_writes_inside_the_locked_history(container: Container, clock: SimulatedClock) -> None:
    clock.set(datetime(2026, 3, 10, tzinfo=UTC))
    await ImportService(container.session_factory, FakeSource(), FakeSource(), clock).import_history(BTC, MarketType.SPOT, JAN, FEB)
    market_id = await _only_market_id(container)
    after_jan_candle = datetime(2026, 1, 1, 0, 1, tzinfo=UTC)
    await _lock(container, market_id, after_jan_candle)
    archive = FakeSource(close="200")

    await ImportService(container.session_factory, archive, FakeSource(), clock).import_history(
        BTC, MarketType.SPOT, datetime(2025, 12, 1, tzinfo=UTC), FEB
    )

    assert archive.calls == [after_jan_candle]  # December and the locked minute are not even downloaded
    async with container.session_factory() as session:
        closes = {row.open_time: row.close for row in await session.scalars(select(CandleRecord))}
    assert closes == {JAN: FakeSource().close, after_jan_candle: 200}


async def test_lock_needs_every_anomaly_decided(container: Container, client: AsyncClient, clock: SimulatedClock) -> None:
    market_id = await _import_btc_spot(container, clock)
    await _login_as(container, client, RoleType.ADMIN)

    refused = await client.post(f"/market/{market_id}/lock")
    assert refused.json()["error"]["code"] == "anomalies_to_review"

    await _keep_all_anomalies(client, market_id)
    locked = (await client.post(f"/market/{market_id}/lock")).json()
    assert locked == {"market_id": market_id, "locked_until": "2026-03-01T00:01:00Z"}  # one minute after the last candle
    [summary] = (await client.get("/market/summary")).json()
    assert summary["locked_until"] == "2026-03-01T00:01:00Z"


async def test_locked_market_is_only_updated(container: Container, client: AsyncClient, clock: SimulatedClock) -> None:
    market_id = await _import_btc_spot(container, clock)
    await _lock(container, market_id, datetime(2026, 3, 1, 0, 1, tzinfo=UTC))
    await _login_as(container, client, RoleType.ADMIN)

    refused = (await client.post("/market/imports", json=BTC_SPOT)).json()
    assert (refused["error"]["code"], refused["error"]["details"]) == ("market_locked", {"markets": ["BTC/USDT spot"]})

    update = await client.post(f"/market/{market_id}/update")
    assert update.status_code == 201
    assert update.json()["request"] == {"coins": ["BTC"], "market_types": ["spot"], "since": "2026-03-01"}


async def test_unlock_allows_imports_again(container: Container, client: AsyncClient, clock: SimulatedClock) -> None:
    market_id = await _import_btc_spot(container, clock)
    await _lock(container, market_id, MAR)
    await _login_as(container, client, RoleType.ADMIN)

    assert (await client.post(f"/market/{market_id}/unlock")).json() == {"market_id": market_id, "locked_until": None}
    assert (await client.post("/market/imports", json=BTC_SPOT)).status_code == 201


async def test_queue_takes_one_import_waiting_and_no_duplicates(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)

    assert (await client.post("/market/imports", json=IMPORT)).status_code == 201
    duplicate = await client.post("/market/imports", json=IMPORT)
    assert duplicate.json()["error"]["code"] == "job_duplicate"
    assert (await client.post("/market/imports", json=BTC_SPOT)).status_code == 201
    full = await client.post("/market/imports", json={**BTC_SPOT, "coins": ["ETH"]})
    assert full.json()["error"]["code"] == "job_queue_full"


async def test_no_lock_while_an_import_is_active(container: Container, client: AsyncClient, clock: SimulatedClock) -> None:
    market_id = await _import_btc_spot(container, clock)
    await _login_as(container, client, RoleType.ADMIN)
    await _keep_all_anomalies(client, market_id)
    await client.post("/market/imports", json=IMPORT)

    assert (await client.post(f"/market/{market_id}/lock")).json()["error"]["code"] == "import_active"


async def test_anomaly_inside_the_locked_history_cannot_be_decided(
    container: Container, client: AsyncClient, clock: SimulatedClock
) -> None:
    market_id = await _import_btc_spot(container, clock)
    await _login_as(container, client, RoleType.ADMIN)
    [first_gap, *_] = (await client.get(f"/market/{market_id}/anomalies")).json()["items"]
    await _lock(container, market_id, MAR)

    refused = await client.post(f"/market/anomalies/{first_gap['id']}/fill", json={})

    assert refused.json()["error"]["code"] == "market_locked"
