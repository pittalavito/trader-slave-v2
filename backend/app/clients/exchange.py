"""What the clients need from a ccxt exchange, and the validation of its responses.

ccxt has no type hints and returns plain lists and dicts. The `Protocol`s say which calls we use;
the Pydantic models check every response at the edge, so a changed or broken answer becomes an
`ExternalServiceError` with a clear message instead of a `KeyError` deep inside the app.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from pydantic import ValidationError as PydanticValidationError

from app.core.errors import ExternalServiceError
from app.core.types import Symbol
from app.engine.contract.models import Candle, Funding

OHLCV_COLUMNS = ("timestamp", "open", "high", "low", "close", "volume")


class OhlcvExchange(Protocol):
    """An exchange that serves candles."""

    async def fetch_ohlcv(self, symbol: str, timeframe: str, since: int | None = None, limit: int | None = None) -> Any: ...

    async def close(self) -> None: ...


class FundingExchange(OhlcvExchange, Protocol):
    """An exchange of perpetuals: candles and funding rates."""

    async def fetch_funding_rate_history(self, symbol: str, since: int | None = None, limit: int | None = None) -> Any: ...


class CcxtCandle(BaseModel):
    """One ccxt OHLCV row: [timestamp ms, open, high, low, close, volume]. Floats become exact Decimals via their text."""

    model_config = ConfigDict(frozen=True)

    timestamp: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None  # some markets send no volume

    def to_candle(self, symbol: Symbol) -> Candle:
        open_time = datetime.fromtimestamp(self.timestamp / 1000, tz=UTC)
        return Candle(symbol, open_time, self.open, self.high, self.low, self.close, self.volume or Decimal(0))


class CcxtFunding(BaseModel):
    """One ccxt funding history entry; the other fields of the response are ignored."""

    model_config = ConfigDict(frozen=True, populate_by_name=True)

    timestamp: int
    rate: Decimal = Field(alias="fundingRate")

    def to_funding(self, symbol: Symbol) -> Funding:
        return Funding(symbol, datetime.fromtimestamp(self.timestamp / 1000, tz=UTC), self.rate)


_FUNDING_LIST = TypeAdapter(list[CcxtFunding])


def parse_candles(rows: Any, source: str) -> list[CcxtCandle]:
    """Validates a fetch_ohlcv response.

    Raises:
        ExternalServiceError: The response is not a list of 6-column rows with numbers.
    """
    try:
        return [CcxtCandle.model_validate(_row_as_dict(row)) for row in rows]
    except (PydanticValidationError, TypeError) as exc:
        raise _bad_response(source, "candles", exc) from exc


def parse_funding(entries: Any, source: str) -> list[CcxtFunding]:
    """Validates a fetch_funding_rate_history response.

    Raises:
        ExternalServiceError: An entry lacks a numeric timestamp or funding rate.
    """
    try:
        return _FUNDING_LIST.validate_python(entries)
    except PydanticValidationError as exc:
        raise _bad_response(source, "funding", exc) from exc


def _row_as_dict(row: Sequence[Any]) -> dict[str, Any]:
    if len(row) < len(OHLCV_COLUMNS):
        raise TypeError(f"OHLCV row with {len(row)} columns instead of {len(OHLCV_COLUMNS)}")
    return dict(zip(OHLCV_COLUMNS, row, strict=False))


def _bad_response(source: str, what: str, exc: Exception) -> ExternalServiceError:
    return ExternalServiceError(
        f"{source} sent {what} in an unexpected format", code=f"{source}_bad_response", details={"reason": str(exc)[:500]}
    )
