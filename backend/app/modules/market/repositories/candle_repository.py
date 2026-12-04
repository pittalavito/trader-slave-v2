"""Queries of the `candles` table and of its derived timeframes (TimescaleDB continuous aggregates)."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, TypedDict, cast

from psycopg import AsyncConnection
from sqlalchemy import ColumnElement, CursorResult, TableClause, column, func, select, table, text

from app.core.types import Period, Symbol, Timeframe
from app.db.repository import Repository
from app.engine.contract.models import Candle
from app.modules.market.repositories.models.query_params import CandlePageQuery
from app.modules.market.repositories.models.tables import CandleRecord

# Continuous aggregates of migration 0003, one per derived timeframe.
TIMEFRAME_VIEWS = {tf: f"candles_{tf.value}" for tf in Timeframe if tf is not Timeframe.M1}

_UPDATED_COLUMNS = ("open", "high", "low", "close", "volume", "approximated")
# Columns sent with COPY, in the order of each row written by `_copy_rows`.
_COPY_COLUMNS = ("market_id", "open_time", "open", "high", "low", "close", "volume", "approximated")
_UPLOAD_TABLE = "candles_upload"  # temporary table of one upsert, dropped at the end of the transaction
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

    async def last_open_time(self, market_id: int) -> datetime | None:
        """Open time of the last stored 1-minute candle of the market, None if there is none."""
        return await self._session.scalar(select(func.max(CandleRecord.open_time)).where(CandleRecord.market_id == market_id))

    async def stored_between(self, market_id: int, period: Period) -> dict[datetime, CandleRecord]:
        """Stored 1-minute candles of the period, by open time."""
        rows = await self._session.scalars(select(CandleRecord).where(*self._in(market_id, period)))
        return {row.open_time: row for row in rows}

    async def upsert(self, market_id: int, candles: list[Candle]) -> int:
        """Stores the candles; a candle already stored for the same minute is overwritten only if it differs.

        Fast path for a month of candles (about 43,000 rows): COPY into a temporary table, then a single
        INSERT ... ON CONFLICT into `candles`. Everything stays in the session's transaction.
        Identical candles are left untouched, so re-importing a period does not invalidate the derived
        timeframes and their refresh has nothing to recompute.

        Returns:
            How many candles were inserted or changed.
        """
        if not candles:
            return 0
        await self._session.execute(text(f"DROP TABLE IF EXISTS {_UPLOAD_TABLE}"))
        await self._session.execute(text(f"CREATE TEMP TABLE {_UPLOAD_TABLE} (LIKE candles INCLUDING DEFAULTS) ON COMMIT DROP"))
        await self._copy_rows(market_id, candles)
        columns = ", ".join(_COPY_COLUMNS)
        updates = ", ".join(f"{name} = EXCLUDED.{name}" for name in _UPDATED_COLUMNS)
        stored_values = ", ".join(f"candles.{name}" for name in _UPDATED_COLUMNS)
        new_values = ", ".join(f"EXCLUDED.{name}" for name in _UPDATED_COLUMNS)
        result = await self._session.execute(
            text(
                f"INSERT INTO candles ({columns}) SELECT {columns} FROM {_UPLOAD_TABLE} "
                f"ON CONFLICT (market_id, open_time) DO UPDATE SET {updates} "
                f"WHERE ({stored_values}) IS DISTINCT FROM ({new_values})"
            )
        )
        return cast(CursorResult[Any], result).rowcount

    async def _copy_rows(self, market_id: int, candles: list[Candle]) -> None:
        """Sends the candles to the upload table with COPY, through the psycopg connection of the session."""
        connection = await self._session.connection()
        raw = await connection.get_raw_connection()
        driver: AsyncConnection[Any] = raw.driver_connection  # type: ignore[assignment]
        statement = f"COPY {_UPLOAD_TABLE} ({', '.join(_COPY_COLUMNS)}) FROM STDIN"
        async with driver.cursor() as cursor, cursor.copy(statement) as copy:
            for candle in candles:
                await copy.write_row((market_id, candle.open_time, *price_values(candle).values(), candle.approximated))

    async def read(self, market_id: int, symbol: Symbol, timeframe: Timeframe, open_times: Period) -> list[Candle]:
        """Candles of the timeframe whose open time falls in `open_times`, in time order."""
        source = _candle_source(timeframe)
        query = (
            select(*(source.c[field] for field in _CANDLE_FIELDS))
            .where(source.c.market_id == market_id, source.c.open_time >= open_times.start, source.c.open_time < open_times.end)
            .order_by(source.c.open_time)
        )
        rows = await self._session.execute(query)
        return [Candle(symbol, *row) for row in rows]

    async def read_page(self, symbol: Symbol, page: CandlePageQuery) -> list[Candle]:
        """One page of candles of the timeframe, in time order (see `CandlePageQuery`)."""
        source = _candle_source(page.timeframe)
        open_time = source.c.open_time
        query = select(*(source.c[field] for field in _CANDLE_FIELDS)).where(source.c.market_id == page.market_id)
        if page.after is not None:
            query = query.where(open_time > page.after).order_by(open_time)
        else:
            if page.before is not None:
                query = query.where(open_time < page.before)
            query = query.order_by(open_time.desc())
        rows = list(await self._session.execute(query.limit(page.limit)))
        candles = [Candle(symbol, *row) for row in rows]
        return candles if page.after is not None else candles[::-1]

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


def _candle_source(timeframe: Timeframe) -> TableClause:
    """The table (1m) or continuous aggregate of the timeframe, as a lightweight table: SQLAlchemy quotes the name."""
    name = "candles" if timeframe is Timeframe.M1 else TIMEFRAME_VIEWS[timeframe]
    return table(name, column("market_id"), *(column(field) for field in _CANDLE_FIELDS))


def _day_start(moment: datetime) -> datetime:
    return moment.replace(hour=0, minute=0, second=0, microsecond=0)
