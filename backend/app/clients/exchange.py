"""What the clients need from a ccxt exchange, and the validation of its responses.

ccxt has no type hints and returns plain lists and dicts. The `Protocol`s say which calls we use;
the Pydantic models check every response at the edge, so a changed or broken answer becomes an
`ExternalServiceError` with a clear message instead of a `KeyError` deep inside the app.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from pydantic import TypeAdapter
from pydantic import ValidationError as PydanticValidationError

from app.clients.models.ccxt_models import CcxtCandle, CcxtFunding
from app.core.errors import ExternalServiceError

OHLCV_COLUMNS = ("timestamp", "open", "high", "low", "close", "volume")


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
