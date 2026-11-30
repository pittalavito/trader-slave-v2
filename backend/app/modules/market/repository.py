"""Queries of the market data tables."""

from datetime import datetime, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import DomainError
from app.core.types import MarketType, Symbol, Timeframe
from app.engine.models import Candle, Funding
from app.modules.market.models import CandleRecord, DataAnomaly, FundingRate, Market
from app.modules.market.schemas import PriceValues

_PRICES = ("open", "high", "low", "close", "volume")
# Continuous aggregates of migration 0003, one per derived timeframe.
TIMEFRAME_VIEWS = {tf: f"candles_{tf.value}" for tf in Timeframe if tf is not Timeframe.M1}


class MarketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_or_create_market(self, source: str, market_type: MarketType, symbol: Symbol) -> int:
        stmt = (
            insert(Market)
            .values(source=source, market_type=market_type, symbol=str(symbol), base_asset=symbol.base)
            .on_conflict_do_nothing(constraint="uq_markets_source_type_symbol")
        )
        await self._session.execute(stmt)
        market_id = await self._session.scalar(
            select(Market.id).where(Market.source == source, Market.market_type == market_type, Market.symbol == str(symbol))
        )
        if market_id is None:  # cannot happen after the insert above, unless the row was deleted in between
            raise DomainError("Market could not be created", code="market_upsert_failed", details={"symbol": str(symbol)})
        return market_id

    async def candle_bounds(self, market_id: int, start: datetime, end: datetime) -> tuple[datetime | None, datetime | None]:
        """Open time of the first and of the last stored candle in [start, end); (None, None) if there is none."""
        row = (
            await self._session.execute(
                select(func.min(CandleRecord.open_time), func.max(CandleRecord.open_time)).where(
                    CandleRecord.market_id == market_id, CandleRecord.open_time >= start, CandleRecord.open_time < end
                )
            )
        ).one()
        return row[0], row[1]

    async def candles_between(self, market_id: int, start: datetime, end: datetime) -> dict[datetime, CandleRecord]:
        rows = await self._session.scalars(
            select(CandleRecord).where(CandleRecord.market_id == market_id, CandleRecord.open_time >= start, CandleRecord.open_time < end)
        )
        return {row.open_time: row for row in rows}

    async def upsert_candles(self, market_id: int, candles: list[Candle]) -> None:
        if not candles:
            return
        stmt = insert(CandleRecord)
        stmt = stmt.on_conflict_do_update(
            index_elements=["market_id", "open_time"], set_={name: stmt.excluded[name] for name in (*_PRICES, "approximated")}
        )
        rows = [{"market_id": market_id, "open_time": candle.open_time, **price_values(candle)} for candle in candles]
        await self._session.execute(stmt, rows)

    async def upsert_funding(self, market_id: int, funding: list[Funding]) -> None:
        if not funding:
            return
        stmt = insert(FundingRate)
        stmt = stmt.on_conflict_do_update(index_elements=["market_id", "funding_time"], set_={"rate": stmt.excluded.rate})
        await self._session.execute(stmt, [{"market_id": market_id, "funding_time": f.time, "rate": f.rate} for f in funding])

    def add_anomalies(self, anomalies: list[DataAnomaly]) -> None:
        self._session.add_all(anomalies)


def price_values(candle: Candle | CandleRecord) -> PriceValues:
    """Prices and volume of a candle. Compared as Decimal, so 100.5 and 100.50 are equal."""
    return PriceValues(open=candle.open, high=candle.high, low=candle.low, close=candle.close, volume=candle.volume)


async def refresh_timeframes(session_factory: async_sessionmaker[AsyncSession], start: datetime, end: datetime) -> None:
    """Recomputes the derived timeframes for [start, end), e.g. after an import.

    The refresh cannot run inside a transaction, hence the autocommit connection.
    """
    # Whole days, so every bucket touching the period is recomputed, up to 1 day.
    start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    end = end.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    async with session_factory() as session:
        conn = await session.connection(execution_options={"isolation_level": "AUTOCOMMIT"})
        for view in TIMEFRAME_VIEWS.values():
            await conn.execute(text("CALL refresh_continuous_aggregate(:view, :start, :end)"), {"view": view, "start": start, "end": end})
