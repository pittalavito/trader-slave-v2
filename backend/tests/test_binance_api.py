from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import ccxt.async_support as ccxt
import pytest

from app.clients.binance_api import BinanceApi
from app.clients.interfaces import HistoricalDataSource
from app.core.errors import ExternalServiceError
from app.core.models.enums import MarketType
from app.core.models.value_models import Symbol
from app.engine.models.market import Funding

BTC = Symbol("BTC", "USDT")
START = datetime(2026, 11, 1, tzinfo=UTC)
START_MS = int(START.timestamp() * 1000)


class FakeExchange:
    """Serves `rows` like Binance: from `since`, at most `limit` per call."""

    def __init__(self, rows: list[list[Any]] | None = None, funding: list[dict[str, Any]] | None = None) -> None:
        self.rows = rows or []
        self.funding = funding or []
        self.calls: list[str] = []

    async def fetch_ohlcv(self, symbol: str, timeframe: str, since: int | None = None, limit: int | None = None) -> list[list[Any]]:
        self.calls.append(symbol)
        return [r for r in self.rows if r[0] >= (since or 0)][:limit]

    async def fetch_funding_rate_history(self, symbol: str, since: int | None = None, limit: int | None = None) -> list[dict[str, Any]]:
        self.calls.append(symbol)
        return [f for f in self.funding if f["timestamp"] >= (since or 0)][:limit]

    async def close(self) -> None:
        pass


async def test_candles_are_paged_until_the_end() -> None:
    rows = [[START_MS + i * 60_000, 100.1, 101, 99, 100.5, 2] for i in range(2500)]
    fake = FakeExchange(rows)

    candles = await BinanceApi(perpetual=fake).fetch_candles(BTC, MarketType.PERPETUAL, START, START + timedelta(minutes=2400))

    assert len(candles) == 2400
    assert candles[0].close == Decimal("100.5")
    assert candles[-1].open_time == START + timedelta(minutes=2399)
    assert fake.calls == ["BTC/USDT:USDT"] * 3


async def test_spot_uses_the_plain_symbol() -> None:
    fake = FakeExchange([[START_MS, 1, 1, 1, 1, None]])

    candles = await BinanceApi(spot=fake).fetch_candles(BTC, MarketType.SPOT, START, START + timedelta(days=1))

    assert fake.calls == ["BTC/USDT"]
    assert candles[0].volume == Decimal(0)


async def test_funding_rates() -> None:
    hours = [START + timedelta(hours=8 * i) for i in range(3)]
    fake = FakeExchange(funding=[{"timestamp": int(h.timestamp() * 1000), "fundingRate": 0.0001} for h in hours])

    funding = await BinanceApi(perpetual=fake).fetch_funding(BTC, START, START + timedelta(hours=16))

    assert funding == [Funding(BTC, hours[0], Decimal("0.0001")), Funding(BTC, hours[1], Decimal("0.0001"))]


async def test_exchange_error_becomes_external_service_error() -> None:
    class Broken(FakeExchange):
        async def fetch_ohlcv(self, symbol: str, timeframe: str, since: int | None = None, limit: int | None = None) -> list[list[Any]]:
            raise ccxt.NetworkError("down")

    with pytest.raises(ExternalServiceError):
        await BinanceApi(spot=Broken()).fetch_candles(BTC, MarketType.SPOT, START, START + timedelta(days=1))


@pytest.mark.parametrize("row", [[START_MS, 1, 1, 1], [START_MS, "abc", 1, 1, 1, 1], [START_MS, 1, 1, 1, None, 1]])
async def test_candles_in_an_unexpected_format_are_an_external_error(row: list[Any]) -> None:
    with pytest.raises(ExternalServiceError) as error:
        await BinanceApi(spot=FakeExchange([row])).fetch_candles(BTC, MarketType.SPOT, START, START + timedelta(days=1))
    assert error.value.code == "binance_bad_response"


async def test_funding_without_rate_is_an_external_error() -> None:
    fake = FakeExchange(funding=[{"timestamp": START_MS, "info": {}}])

    with pytest.raises(ExternalServiceError) as error:
        await BinanceApi(perpetual=fake).fetch_funding(BTC, START, START + timedelta(hours=16))
    assert error.value.code == "binance_bad_response"


def test_api_is_a_historical_data_source() -> None:
    source: HistoricalDataSource = BinanceApi(FakeExchange(), FakeExchange())
    assert source.source == "binance"
