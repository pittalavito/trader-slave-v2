from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.core.container import Container
from app.core.models.enums import MarketType
from app.modules.market.models.enums import AnomalyStatus, AnomalyType
from app.modules.market.repositories.models.tables import CandleRecord, DataAnomaly, Market

T0 = datetime(2026, 1, 1, tzinfo=UTC)


def _candle(market_id: int) -> CandleRecord:
    price = Decimal("91230.5")
    return CandleRecord(market_id=market_id, open_time=T0, open=price, high=price, low=price, close=price, volume=Decimal("1.25"))


async def _market(container: Container) -> int:
    async with container.session_factory() as session:
        market = Market(source="binance", market_type=MarketType.PERPETUAL, symbol="BTC/USDT", base_asset="BTC")
        session.add(market)
        await session.commit()
        return market.id


async def test_candles_is_a_hypertable(container: Container) -> None:
    async with container.db_engine.connect() as conn:
        name = await conn.scalar(text("SELECT hypertable_name FROM timescaledb_information.hypertables WHERE hypertable_name = 'candles'"))
    assert name == "candles"


async def test_candle_round_trip_keeps_decimals(container: Container) -> None:
    market_id = await _market(container)
    async with container.session_factory() as session:
        session.add(_candle(market_id))
        await session.commit()
        stored = await session.scalar(select(CandleRecord))
    assert stored is not None
    assert stored.close == Decimal("91230.5")
    assert stored.approximated is False


async def test_duplicate_candle_is_rejected(container: Container) -> None:
    market_id = await _market(container)
    async with container.session_factory() as session:
        session.add(_candle(market_id))
        await session.commit()
        session.add(_candle(market_id))
        with pytest.raises(IntegrityError):
            await session.commit()


async def test_same_market_cannot_be_added_twice(container: Container) -> None:
    await _market(container)
    with pytest.raises(IntegrityError):
        await _market(container)


async def test_anomaly_starts_to_review(container: Container) -> None:
    market_id = await _market(container)
    async with container.session_factory() as session:
        session.add(DataAnomaly(market_id=market_id, anomaly_type=AnomalyType.GAP, start_time=T0, end_time=T0))
        await session.commit()
        anomaly = await session.scalar(select(DataAnomaly))
    assert anomaly is not None
    assert anomaly.status == AnomalyStatus.TO_REVIEW
    assert anomaly.details == {}
