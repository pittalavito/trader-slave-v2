"""Binance public data archive (data.binance.vision): monthly files of candles and funding.

Used for the bulk of the history. Each month is one zip with one CSV, plus a
`.CHECKSUM` file with its SHA-256. The current month is not in the archive yet:
those days come from the API (ccxt).
"""

import csv
import hashlib
import io
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal

import httpx

from app.core.errors import ExternalServiceError
from app.core.observability import observed
from app.core.types import MarketType, Symbol
from app.engine.models import Candle, Funding

BASE_URL = "https://data.binance.vision/data"
_PATHS = {MarketType.SPOT: "spot", MarketType.PERPETUAL: "futures/um"}
# Timestamps above this are microseconds: in milliseconds it would be the year 5138.
_MICROSECONDS_THRESHOLD = 10**14


class BinanceArchive:
    source = "binance"

    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    @observed(name="binance_archive.fetch_candles", fields=["symbol", "market_type", "start", "end"])
    async def fetch_candles(self, symbol: Symbol, market_type: MarketType, start: datetime, end: datetime) -> list[Candle]:
        pair = _pair(symbol)
        candles: list[Candle] = []
        for year, month in _months(start, end):
            name = f"{pair}-1m-{year}-{month:02d}"
            rows = await self._monthly_rows(f"{_PATHS[market_type]}/monthly/klines/{pair}/1m/{name}.zip")
            for row in rows:
                candle = Candle(symbol, _time(row[0]), Decimal(row[1]), Decimal(row[2]), Decimal(row[3]), Decimal(row[4]), Decimal(row[5]))
                if start <= candle.open_time < end:
                    candles.append(candle)
        return candles

    @observed(name="binance_archive.fetch_funding", fields=["symbol", "start", "end"])
    async def fetch_funding(self, symbol: Symbol, start: datetime, end: datetime) -> list[Funding]:
        pair = _pair(symbol)
        funding: list[Funding] = []
        for year, month in _months(start, end):
            rows = await self._monthly_rows(f"futures/um/monthly/fundingRate/{pair}/{pair}-fundingRate-{year}-{month:02d}.zip")
            for row in rows:
                # Columns: calc_time, funding_interval_hours, last_funding_rate.
                rate = Funding(symbol, _time(row[0]), Decimal(row[2]))
                if start <= rate.time < end:
                    funding.append(rate)
        return funding

    async def _monthly_rows(self, path: str) -> list[list[str]]:
        """CSV rows of one monthly file, header excluded. Empty if the month is not published."""
        zip_bytes = await self._get(path)
        if zip_bytes is None:
            return []
        checksum = await self._get(path + ".CHECKSUM")
        if checksum is None or checksum.split()[0].decode() != hashlib.sha256(zip_bytes).hexdigest():
            raise ExternalServiceError("Binance archive file failed the checksum", code="binance_checksum", details={"path": path})
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
            text = archive.read(archive.namelist()[0]).decode()
        # Futures files start with a header row, older spot files do not.
        return [row for row in csv.reader(io.StringIO(text)) if row and row[0].isdigit()]

    async def _get(self, path: str) -> bytes | None:
        try:
            response = await self._http.get(f"{BASE_URL}/{path}")
        except httpx.HTTPError as exc:
            raise ExternalServiceError("Binance archive not reachable", code="binance_archive_error", details={"reason": str(exc)}) from exc
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise ExternalServiceError(
                "Binance archive refused the request", code="binance_archive_error", details={"status": response.status_code}
            )
        return response.content


def _pair(symbol: Symbol) -> str:
    return f"{symbol.base}{symbol.quote}"


def _months(start: datetime, end: datetime) -> Iterator[tuple[int, int]]:
    year, month = start.year, start.month
    while datetime(year, month, 1, tzinfo=UTC) < end:
        yield year, month
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)


def _time(value: str) -> datetime:
    # Milliseconds, except spot files from 2025 on, which use microseconds.
    timestamp = int(value)
    is_microseconds = timestamp > _MICROSECONDS_THRESHOLD
    return datetime.fromtimestamp(timestamp / 1_000_000 if is_microseconds else timestamp / 1000, tz=UTC)
