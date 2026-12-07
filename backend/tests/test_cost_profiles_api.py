from typing import Any

from httpx import AsyncClient

from app.core.container import Container
from app.core.models.enums import RoleType
from tests.test_market_import_run import _login_as


def _profile(**changes: Any) -> dict[str, Any]:
    profile = {
        "name": "Kraken perpetual",
        "market_type": "perpetual",
        "maker_fee": "0.0002",
        "taker_fee": "0.0005",
        "default_slippage": "0.0005",
        "slippages": {"SOL": "0.0008"},
        "quantity_rules": {"SOL": {"step": "0.1", "minimum": "0.1"}},
        "note": "From the Kraken fee page",
    }
    return {**profile, **changes}


async def test_admin_creates_edits_and_deletes_a_profile(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    created = await client.post("/cost-profiles", json=_profile())
    assert created.status_code == 201
    profile = created.json()
    assert profile["slippages"] == {"SOL": "0.0008"}
    assert profile["quantity_rules"] == {"SOL": {"step": "0.1", "minimum": "0.1"}}

    edited = await client.put(f"/cost-profiles/{profile['id']}", json=_profile(taker_fee="0.0004", slippages={}))
    assert edited.json()["taker_fee"] == "0.0004"
    assert edited.json()["slippages"] == {}
    assert [item["name"] for item in (await client.get("/cost-profiles")).json()] == ["Kraken perpetual"]

    assert (await client.delete(f"/cost-profiles/{profile['id']}")).status_code == 204
    assert (await client.get("/cost-profiles")).json() == []
    assert (await client.delete(f"/cost-profiles/{profile['id']}")).status_code == 404


async def test_profile_names_are_unique(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    first = (await client.post("/cost-profiles", json=_profile())).json()
    other = (await client.post("/cost-profiles", json=_profile(name="Other"))).json()
    assert (await client.post("/cost-profiles", json=_profile())).json()["error"]["code"] == "profile_name_taken"
    renamed = await client.put(f"/cost-profiles/{other['id']}", json=_profile())
    assert renamed.json()["error"]["code"] == "profile_name_taken"
    assert (await client.put(f"/cost-profiles/{first['id']}", json=_profile())).status_code == 200  # same name, same profile


async def test_values_out_of_range_are_refused(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.ADMIN)
    assert (await client.post("/cost-profiles", json=_profile(taker_fee="0.5"))).status_code == 422  # 50%: a typing mistake
    assert (await client.post("/cost-profiles", json=_profile(slippages={"DOGE": "0.001"}))).status_code == 422  # not a downloaded coin
    bad_step = {"SOL": {"step": "0", "minimum": "1"}}
    assert (await client.post("/cost-profiles", json=_profile(quantity_rules=bad_step))).status_code == 422


async def test_only_the_admin_manages_profiles(container: Container, client: AsyncClient) -> None:
    await _login_as(container, client, RoleType.USER)
    assert (await client.get("/cost-profiles")).status_code == 403
    assert (await client.post("/cost-profiles", json=_profile())).status_code == 403
