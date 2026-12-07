"""API of the admin chart: candles in pages, funding, anomalies to review and their decision."""

from httpx import AsyncClient

from app.core.clock import SimulatedClock
from app.core.container import Container
from app.core.models.enums import RoleType
from tests.test_market_history import _import_btc_spot
from tests.test_market_import_run import _login_as
from tests.test_market_reader import _store


async def test_candles_come_in_pages_before_or_after_a_time(container: Container, client: AsyncClient) -> None:
    market_id = await _store(container, 90)  # 1-minute candles from 00:00 to 01:29, the close is the minute number
    await _login_as(container, client, RoleType.ADMIN)
    url = f"/market/{market_id}/candles"

    latest = (await client.get(url, params={"timeframe": "1m", "limit": 3})).json()
    before = (await client.get(url, params={"timeframe": "1m", "limit": 2, "before": "2026-01-01T00:10:00Z"})).json()
    after = (await client.get(url, params={"timeframe": "1m", "limit": 2, "after": "2026-01-01T00:10:00Z"})).json()
    hours = (await client.get(url, params={"timeframe": "1h"})).json()

    assert [candle["close"] for candle in latest] == ["87", "88", "89"]
    assert [candle["open_time"] for candle in before] == ["2026-01-01T00:08:00Z", "2026-01-01T00:09:00Z"]
    assert [candle["open_time"] for candle in after] == ["2026-01-01T00:11:00Z", "2026-01-01T00:12:00Z"]
    assert [(candle["open"], candle["close"], candle["approximated"]) for candle in hours] == [("0", "59", True), ("60", "89", False)]


async def test_candle_query_is_checked(container: Container, client: AsyncClient) -> None:
    market_id = await _store(container, 5)
    await _login_as(container, client, RoleType.ADMIN)
    both = {"timeframe": "1m", "before": "2026-01-01T00:10:00Z", "after": "2026-01-01T00:00:00Z"}

    assert (await client.get(f"/market/{market_id}/candles", params=both)).status_code == 422
    assert (await client.get(f"/market/{market_id}/candles", params={"timeframe": "2m"})).status_code == 422
    assert (await client.get(f"/market/{market_id}/candles", params={"timeframe": "1m", "limit": 2001})).status_code == 422
    assert (await client.get("/market/999/candles", params={"timeframe": "1m"})).status_code == 404


async def test_funding_of_a_period(container: Container, client: AsyncClient) -> None:
    market_id = await _store(container, 5)
    await _login_as(container, client, RoleType.ADMIN)

    funding = await client.get(f"/market/{market_id}/funding", params={"start": "2026-01-01T00:00:00Z", "end": "2026-01-02T00:00:00Z"})

    assert funding.json() == [{"time": "2026-01-01T00:00:00Z", "rate": "0.0001"}]


async def test_anomalies_to_review_are_decided(container: Container, client: AsyncClient, clock: SimulatedClock) -> None:
    market_id = await _import_btc_spot(container, clock)  # one candle on Jan 1, Feb 1 and Mar 1: two gaps
    await _login_as(container, client, RoleType.ADMIN)

    page = (await client.get(f"/market/{market_id}/anomalies", params={"limit": 1})).json()
    assert page["total"] == 2
    [gap] = page["items"]
    assert (gap["anomaly_type"], gap["start_time"], gap["details"]) == ("gap", "2026-01-01T00:01:00Z", {"missing_minutes": 44639})

    filled = (await client.post(f"/market/anomalies/{gap['id']}/fill", json={"note": "exchange maintenance"})).json()
    assert (filled["status"], filled["note"]) == ("filled", "exchange maintenance")
    candles = (await client.get(f"/market/{market_id}/candles", params={"timeframe": "1d", "before": "2026-01-03T00:00:00Z"})).json()
    assert [candle["approximated"] for candle in candles][-2:] == [True, True]

    remaining = (await client.get(f"/market/{market_id}/anomalies")).json()
    assert remaining["total"] == 1
    kept = (await client.post(f"/market/anomalies/{remaining['items'][0]['id']}/keep", json={})).json()
    assert kept["status"] == "kept"
    assert (await client.get(f"/market/{market_id}/anomalies")).json() == {"items": [], "total": 0}


async def test_only_admins_see_the_chart(container: Container, client: AsyncClient) -> None:
    market_id = await _store(container, 5)
    await _login_as(container, client, RoleType.USER)

    assert (await client.get(f"/market/{market_id}/candles", params={"timeframe": "1m"})).status_code == 403
    assert (await client.post("/market/anomalies/1/keep", json={})).status_code == 403
