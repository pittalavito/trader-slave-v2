from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import text

from app.core.container import Container
from app.core.models.enums import MarketType
from app.core.models.value_models import MarketRef, Period, Symbol
from app.engine.models.market import Candle
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.market_repository import MarketRepository

BTC = Symbol("BTC", "USDT")
T0 = datetime(2026, 1, 1, tzinfo=UTC)


async def _store_ten_minutes(container: Container) -> int:
    """Ten 1-minute candles: open 100 + i, close 101 + i, high 102 + i, low 99 + i, volume 1."""
    candles = [
        Candle(BTC, T0 + timedelta(minutes=i), Decimal(100 + i), Decimal(102 + i), Decimal(99 + i), Decimal(101 + i), Decimal(1))
        for i in range(10)
    ]
    async with container.session_factory.begin() as session:
        market_id = await MarketRepository(session).get_or_create(MarketRef("binance", MarketType.SPOT, BTC))
        await CandleRepository(session).upsert(market_id, candles)
        await session.execute(text("UPDATE candles SET approximated = true WHERE open_time = :t"), {"t": T0 + timedelta(minutes=7)})
    return market_id


async def _five_minute_candles(container: Container, market_id: int) -> list[tuple[object, ...]]:
    async with container.db_engine.connect() as conn:
        rows = await conn.execute(
            text("SELECT open_time, open, high, low, close, volume, approximated FROM candles_5m WHERE market_id = :m ORDER BY open_time"),
            {"m": market_id},
        )
        return [tuple(row) for row in rows]


async def test_five_minute_candles_after_refresh(container: Container) -> None:
    market_id = await _store_ten_minutes(container)

    async with container.session_factory() as session:
        await CandleRepository(session).refresh_timeframes(Period(T0, T0 + timedelta(days=1)))

    assert await _five_minute_candles(container, market_id) == [
        (T0, Decimal(100), Decimal(106), Decimal(99), Decimal(105), Decimal(5), False),
        (T0 + timedelta(minutes=5), Decimal(105), Decimal(111), Decimal(104), Decimal(110), Decimal(5), True),
    ]


async def test_candles_not_refreshed_yet_are_computed_on_the_fly(container: Container) -> None:
    market_id = await _store_ten_minutes(container)

    rows = await _five_minute_candles(container, market_id)

    assert [row[0] for row in rows] == [T0, T0 + timedelta(minutes=5)]


async def test_every_timeframe_has_its_view(container: Container) -> None:
    async with container.db_engine.connect() as conn:
        views = set(await conn.scalars(text("SELECT view_name FROM timescaledb_information.continuous_aggregates")))
    assert views == {"candles_3m", "candles_5m", "candles_15m", "candles_30m", "candles_1h", "candles_4h", "candles_1d"}
