"""Queries of the `candles` table and of its derived timeframes (TimescaleDB continuous aggregates)."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import TypedDict

from sqlalchemy import ColumnElement, column, func, select, table, text
from sqlalchemy.dialects.postgresql import insert

from app.core.types import Period, Symbol, Timeframe
from app.db.repository import Repository
from app.engine.models import Candle
from app.modules.market.repositories.models.tables import CandleRecord

# Continuous aggregates of migration 0003, one per derived timeframe.
TIMEFRAME_VIEWS = {tf: f"candles_{tf.value}" for tf in Timeframe if tf is not Timeframe.M1}

_UPDATED_COLUMNS = ("open", "high", "low", "close", "volume", "approximated")
# Columns of the candles table and of its views, in the order of the Candle fields (after the symbol).
_CANDLE_FIELDS = ("open_time", "open", "high", "low", "close", "volume", "approximated")


class PriceValues(TypedDict):
    """Prices and volume of one candle, compared as Decimal (100.5 equals 100.50)."""

    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal


def price_values(candle: Candle | CandleRecord) -> PriceValues:
    """Prices and volume of a candle, stored or just downloaded."""
    return PriceValues(open=candle.open, high=candle.high, low=candle.low, close=candle.close, volume=candle.volume)


class CandleRepository(Repository[CandleRecord]):
    model = CandleRecord

    async def bounds(self, market_id: int, period: Period) -> tuple[datetime | None, datetime | None]:
        """Open time of the first and of the last stored candle in the period; (None, None) if there is none."""
        query = select(func.min(CandleRecord.open_time), func.max(CandleRecord.open_time)).where(*self._in(market_id, period))
        row = (await self._session.execute(query)).one()
        return row[0], row[1]

    async def stored_between(self, market_id: int, period: Period) -> dict[datetime, CandleRecord]:
        """Stored 1-minute candles of the period, by open time."""
        rows = await self._session.scalars(select(CandleRecord).where(*self._in(market_id, period)))
        return {row.open_time: row for row in rows}

    async def upsert(self, market_id: int, candles: list[Candle]) -> None:
        """Stores the candles; a candle already stored for the same minute is overwritten."""
        if not candles:
            return
        stmt = insert(CandleRecord)
        updated = {name: stmt.excluded[name] for name in _UPDATED_COLUMNS}
        stmt = stmt.on_conflict_do_update(index_elements=["market_id", "open_time"], set_=updated)
        rows = [_row(market_id, candle) for candle in candles]
        await self._session.execute(stmt, rows)

    async def read(self, market_id: int, symbol: Symbol, timeframe: Timeframe, open_times: Period) -> list[Candle]:
        """Candles of the timeframe whose open time falls in `open_times`, in time order."""
        # Lightweight table description: SQLAlchemy quotes the name, no SQL is built from strings.
        name = "candles" if timeframe is Timeframe.M1 else TIMEFRAME_VIEWS[timeframe]
        source = table(name, column("market_id"), *(column(field) for field in _CANDLE_FIELDS))
        query = (
            select(*(source.c[field] for field in _CANDLE_FIELDS))
            .where(source.c.market_id == market_id, source.c.open_time >= open_times.start, source.c.open_time < open_times.end)
            .order_by(source.c.open_time)
        )
        rows = await self._session.execute(query)
        return [Candle(symbol, *row) for row in rows]

    async def refresh_timeframes(self, period: Period) -> None:
        """Recomputes the derived timeframes for the period, e.g. after an import.

        The refresh cannot run inside a transaction: the session must be fresh, it is switched to autocommit.
        """
        # Whole days, so every bucket touching the period is recomputed, up to 1 day.
        start = _day_start(period.start)
        end = _day_start(period.end) + timedelta(days=1)
        conn = await self._session.connection(execution_options={"isolation_level": "AUTOCOMMIT"})
        for view in TIMEFRAME_VIEWS.values():
            await conn.execute(text("CALL refresh_continuous_aggregate(:view, :start, :end)"), {"view": view, "start": start, "end": end})

    @staticmethod
    def _in(market_id: int, period: Period) -> tuple[ColumnElement[bool], ...]:
        return CandleRecord.market_id == market_id, CandleRecord.open_time >= period.start, CandleRecord.open_time < period.end


def _row(market_id: int, candle: Candle) -> dict[str, object]:
    return {"market_id": market_id, "open_time": candle.open_time, "approximated": candle.approximated, **price_values(candle)}


def _day_start(moment: datetime) -> datetime:
    return moment.replace(hour=0, minute=0, second=0, microsecond=0)
