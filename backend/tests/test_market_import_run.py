"""A whole import run (several markets, progress, stop) and the API of the admin page."""

from datetime import UTC, date, datetime

from httpx import AsyncClient

from app.core.clock import SimulatedClock
from app.core.container import Container
from app.core.models.enums import MarketType, RoleType
from app.core.models.value_models import Symbol
from app.core.queue import Progress, StopRequested
from app.modules.market.services.helpers.import_setup import quality_service
from app.modules.market.services.import_run_service import ImportRunService
from app.modules.market.services.import_service import ImportService
from app.modules.users.services.user_service import UserService
from tests.test_market_import import FakeSource

NOW = datetime(2026, 3, 10, tzinfo=UTC)
PASSWORD = "password-lunga-di-prova"
BTC, ETH = Symbol("BTC", "USDT"), Symbol("ETH", "USDT")


class RecordingControl:
    def __init__(self, stop_after: int | None = None) -> None:
        self.reports: list[Progress] = []
        self.stop_after = stop_after

    async def report_progress(self, progress: Progress) -> None:
        self.reports.append(progress)

    async def check_stop(self) -> None:
        if self.stop_after is not None and len(self.reports) >= self.stop_after:
            raise StopRequested


def _runner(container: Container, clock: SimulatedClock) -> ImportRunService:
    clock.set(NOW)
    importer = ImportService(container.session_factory, FakeSource(), FakeSource(), clock)
    return ImportRunService(importer, quality_service(container), clock)


async def test_run_reports_each_month_and_the_final_totals(container: Container, clock: SimulatedClock) -> None:
    control = RecordingControl()

    totals = await _runner(container, clock).run([(BTC, MarketType.SPOT), (ETH, MarketType.SPOT)], date(2026, 1, 1), control)

    assert totals.candles_written == 6  # 3 months x 2 markets, one candle each
    assert [(report.done, report.total) for report in control.reports] == [(1, 6), (2, 6), (3, 6), (4, 6), (5, 6), (6, 6), (6, 6)]
    assert control.reports[0].label == "BTC/USDT spot 2026-01"
    assert control.reports[3].counts == {"candles_written": 4, "market_number": 2, "month_number": 1, "months_per_market": 3}
    assert control.reports[-1].counts == {"candles_written": 6, "anomalies_found": totals.anomalies_found}


async def test_run_stops_after_the_month_in_progress(container: Container, clock: SimulatedClock) -> None:
    control = RecordingControl(stop_after=2)

    try:
        await _runner(container, clock).run([(BTC, MarketType.SPOT)], date(2026, 1, 1), control)
        raise AssertionError("the run should have stopped")
    except StopRequested:
        pass

    assert [report.label for report in control.reports] == ["BTC/USDT spot 2026-01", "BTC/USDT spot 2026-02"]


async def _login_as(container: Container, client: AsyncClient, role: RoleType) -> None:
    email = f"{role.value}@example.com"
    await UserService(container.session_factory, container.passwords).create(email, PASSWORD, role)
    response = await client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200


IMPORT = {"coins": ["SOL", "BTC"], "market_types": ["spot", "perpetual"], "since": "2025-12-01"}


async def test_admin_queues_lists_and_stops_an_import(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)

    created = await client.post("/market/imports", json=IMPORT)
    assert created.status_code == 201
    job = created.json()
    assert (job["status"], job["request"], job["candles_written"]) == ("pending", IMPORT, 0)

    listed = (await client.get("/market/imports")).json()
    assert [item["id"] for item in listed] == [job["id"]]

    stopped = (await client.post(f"/market/imports/{job['id']}/stop")).json()
    assert (stopped["status"], stopped["is_stop_requested"]) == ("stopped", True)
    assert (await client.post(f"/market/imports/{job['id']}/stop")).json()["error"]["code"] == "job_finished"


async def test_import_request_is_checked(container: Container, client: AsyncClient, clock: SimulatedClock) -> None:
    await _login_as(container, client, RoleType.ADMIN)

    assert (await client.post("/market/imports", json={**IMPORT, "coins": []})).status_code == 422
    assert (await client.post("/market/imports", json={**IMPORT, "coins": ["DOGE"]})).status_code == 422
    assert (await client.post("/market/imports", json={**IMPORT, "since": "2016-12-31"})).status_code == 422
    future = await client.post("/market/imports", json={**IMPORT, "since": "2026-01-02"})  # the test clock is at 2026-01-01
    assert future.json()["error"]["code"] == "since_in_future"


async def test_only_admins_see_market_data(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.OBSERVER)

    assert (await client.get("/market/summary")).status_code == 403
    assert (await client.post("/market/imports", json=IMPORT)).status_code == 403


async def test_summary_lists_the_stored_markets(container: Container, client: AsyncClient, clock: SimulatedClock) -> None:
    await _runner(container, clock).run([(BTC, MarketType.PERPETUAL)], date(2026, 1, 1), RecordingControl())
    await _login_as(container, client, RoleType.ADMIN)

    summary = (await client.get("/market/summary")).json()

    assert [(item["symbol"], item["market_type"], item["candles"]) for item in summary] == [("BTC/USDT", "perpetual", 3)]
