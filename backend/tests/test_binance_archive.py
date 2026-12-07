import hashlib
import io
import zipfile
from datetime import UTC, datetime
from decimal import Decimal

import httpx
import pytest

from app.clients.binance.archive import BinanceArchive
from app.clients.interfaces import HistoricalDataSource
from app.core.errors import ExternalServiceError
from app.core.models.enums import MarketType
from app.core.models.value_models import Symbol
from app.engine.models.market import Candle, Funding

BTC = Symbol("BTC", "USDT")
JAN = datetime(2025, 1, 1, tzinfo=UTC)
FEB = datetime(2025, 2, 1, tzinfo=UTC)
JAN_MS = int(JAN.timestamp() * 1000)


def _zip(csv_text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("data.csv", csv_text)
    return buffer.getvalue()


def _archive(files: dict[str, bytes], bad_checksum: bool = False) -> tuple[BinanceArchive, list[str]]:
    """An archive client whose HTTP calls are answered from `files` (path -> zip)."""
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/data/")
        requested.append(path)
        if path.endswith(".CHECKSUM") and path.removesuffix(".CHECKSUM") in files:
            digest = "0" * 64 if bad_checksum else hashlib.sha256(files[path.removesuffix(".CHECKSUM")]).hexdigest()
            return httpx.Response(200, content=f"{digest}  file.zip\n".encode())
        if path in files:
            return httpx.Response(200, content=files[path])
        return httpx.Response(404)

    return BinanceArchive(httpx.AsyncClient(transport=httpx.MockTransport(handler))), requested


async def test_perpetual_candles_skip_the_header_and_keep_the_period() -> None:
    csv_text = (
        "open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore\n"
        f"{JAN_MS},93500.1,93600,93400.5,93550.2,12.5,0,0,0,0,0,0\n"
        f"{JAN_MS + 60_000},93550.2,93700,93500,93650,8,0,0,0,0,0,0\n"
    )
    archive, requested = _archive({"futures/um/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2025-01.zip": _zip(csv_text)})

    candles = await archive.fetch_candles(BTC, MarketType.PERPETUAL, JAN, datetime(2025, 1, 1, 0, 1, tzinfo=UTC))

    assert candles == [Candle(BTC, JAN, Decimal("93500.1"), Decimal("93600"), Decimal("93400.5"), Decimal("93550.2"), Decimal("12.5"))]
    assert requested[0] == "futures/um/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2025-01.zip"


async def test_spot_candles_in_microseconds() -> None:
    csv_text = f"{JAN_MS * 1000},1,2,0.5,1.5,3,0,0,0,0,0,0\n"
    archive, _ = _archive({"spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2025-01.zip": _zip(csv_text)})

    candles = await archive.fetch_candles(BTC, MarketType.SPOT, JAN, FEB)

    assert [c.open_time for c in candles] == [JAN]


async def test_month_not_published_gives_no_candles() -> None:
    archive, requested = _archive({})

    assert await archive.fetch_candles(BTC, MarketType.SPOT, JAN, datetime(2025, 3, 1, tzinfo=UTC)) == []
    assert [p.split("-1m-")[1] for p in requested] == ["2025-01.zip", "2025-02.zip"]


async def test_wrong_checksum_is_an_error() -> None:
    archive, _ = _archive({"spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2025-01.zip": _zip("1,1,1,1,1,1\n")}, bad_checksum=True)

    with pytest.raises(ExternalServiceError):
        await archive.fetch_candles(BTC, MarketType.SPOT, JAN, FEB)


async def test_funding_rates() -> None:
    csv_text = f"calc_time,funding_interval_hours,last_funding_rate\n{JAN_MS},8,0.00010000\n"
    archive, _ = _archive({"futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2025-01.zip": _zip(csv_text)})

    assert await archive.fetch_funding(BTC, JAN, FEB) == [Funding(BTC, JAN, Decimal("0.00010000"))]


def test_archive_is_a_historical_data_source() -> None:
    source: HistoricalDataSource = BinanceArchive(httpx.AsyncClient())
    assert source.source == "binance"


@pytest.mark.parametrize("bad_row", ["{ms},1,2,abc,1.5,3", "{ms},1,2,0.5", "{ms},1,2,0.5,NaN,3"])
async def test_broken_row_names_file_and_line(bad_row: str) -> None:
    path = "spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2025-01.zip"
    csv_text = f"{JAN_MS},1,2,0.5,1.5,3\n" + bad_row.format(ms=JAN_MS + 60_000) + "\n"
    archive, _ = _archive({path: _zip(csv_text)})

    with pytest.raises(ExternalServiceError) as error:
        await archive.fetch_candles(BTC, MarketType.SPOT, JAN, FEB)

    assert error.value.code == "binance_bad_row"
    assert (error.value.details["path"], error.value.details["line"]) == (path, 2)
