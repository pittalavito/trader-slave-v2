from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import cast

import pytest
from sqlalchemy import select, text

from app.core.container import Container
from app.core.errors import DomainError
from app.core.models.enums import MarketType
from app.core.models.value_models import MarketRef, Period, Symbol
from app.engine.models.market import Candle
from app.modules.market.models.enums import AnomalyStatus, AnomalyType
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.market.repositories.models.columns import GapDetails, SuspiciousDetails
from app.modules.market.repositories.models.query_params import QualityThresholds
from app.modules.market.repositories.models.tables import CandleRecord, DataAnomaly
from app.modules.market.services.quality_service import QualityService

BTC = Symbol("BTC", "USDT")
T0 = datetime(2026, 1, 1, tzinfo=UTC)
DAY = Period(T0, T0 + timedelta(days=1))
THRESHOLDS = QualityThresholds(max_move=Decimal("0.1"), max_range=Decimal("0.1"))


def _candle(minute: int, close: str = "100", volume: str = "1") -> Candle:
    price = Decimal(close)
    return Candle(BTC, T0 + timedelta(minutes=minute), price, price, price, price, Decimal(volume))


async def _setup(container: Container, candles: list[Candle]) -> tuple[QualityService, int]:
    async with container.session_factory.begin() as session:
        market_id = await MarketRepository(session).get_or_create(MarketRef("binance", MarketType.SPOT, BTC))
        await CandleRepository(session).upsert(market_id, candles)
    return QualityService(container.session_factory, THRESHOLDS), market_id


async def _anomalies(container: Container) -> list[DataAnomaly]:
    async with container.session_factory() as session:
        return list(await session.scalars(select(DataAnomaly).order_by(DataAnomaly.start_time)))


async def test_gap_is_found_once(container: Container) -> None:
    checker, market_id = await _setup(container, [_candle(0), _candle(1), _candle(5)])

    assert await checker.check(market_id, DAY) == 1
    assert await checker.check(market_id, DAY) == 0  # already recorded

    [gap] = await _anomalies(container)
    assert (gap.anomaly_type, gap.status) == (AnomalyType.GAP, AnomalyStatus.TO_REVIEW)
    assert (gap.start_time, gap.end_time) == (T0 + timedelta(minutes=2), T0 + timedelta(minutes=4))
    assert cast(GapDetails, gap.details) == {"missing_minutes": 3}


async def test_spike_and_zero_volume_move_are_suspicious(container: Container) -> None:
    zero_volume_move = Candle(BTC, T0 + timedelta(minutes=3), Decimal(100), Decimal(101), Decimal(100), Decimal(100), Decimal(0))
    checker, market_id = await _setup(container, [_candle(0), _candle(1, close="150"), _candle(2), zero_volume_move])

    assert await checker.check(market_id, DAY) == 3

    anomalies = await _anomalies(container)
    assert [a.anomaly_type for a in anomalies] == [AnomalyType.SUSPICIOUS] * 3
    assert [a.start_time for a in anomalies] == [T0 + timedelta(minutes=m) for m in (1, 2, 3)]
    spike = cast(SuspiciousDetails, anomalies[0].details)
    assert (spike["close"], spike["previous_close"]) == ("150", "100")  # text: the exact Decimal value is kept


async def test_filled_gap_gets_flat_approximated_candles(container: Container) -> None:
    checker, market_id = await _setup(container, [_candle(0, close="100"), _candle(4, close="104")])
    await checker.check(market_id, DAY)
    [gap] = await _anomalies(container)

    await checker.decide(gap.id, AnomalyStatus.FILLED, "Exchange maintenance")

    async with container.session_factory() as session:
        filled = list(await session.scalars(select(CandleRecord).where(CandleRecord.approximated).order_by(CandleRecord.open_time)))
        five_minutes = await session.scalar(text("SELECT approximated FROM candles_5m WHERE market_id = :m"), {"m": market_id})
    assert [c.open_time for c in filled] == [T0 + timedelta(minutes=m) for m in (1, 2, 3)]
    assert all(c.close == Decimal(100) and c.volume == 0 for c in filled)
    assert five_minutes is True
    [gap] = await _anomalies(container)
    assert (gap.status, gap.note) == (AnomalyStatus.FILLED, "Exchange maintenance")


async def test_only_gaps_can_be_filled(container: Container) -> None:
    checker, market_id = await _setup(container, [_candle(0), _candle(1, close="150")])
    await checker.check(market_id, DAY)
    [spike] = await _anomalies(container)

    with pytest.raises(DomainError):
        await checker.decide(spike.id, AnomalyStatus.FILLED, "no")
    await checker.decide(spike.id, AnomalyStatus.KEPT, "Real flash crash")

    [spike] = await _anomalies(container)
    assert spike.status == AnomalyStatus.KEPT


async def test_gap_crossing_the_start_of_the_period_is_found(container: Container) -> None:
    checker, market_id = await _setup(container, [_candle(0), _candle(10)])

    # The period starts in the middle of the gap: the candle before it still counts.
    assert await checker.check(market_id, Period(T0 + timedelta(minutes=5), DAY.end)) == 1

    [gap] = await _anomalies(container)
    assert (gap.start_time, gap.end_time) == (T0 + timedelta(minutes=1), T0 + timedelta(minutes=9))


async def test_gap_without_a_candle_before_cannot_be_filled(container: Container) -> None:
    checker, market_id = await _setup(container, [_candle(0), _candle(4)])
    await checker.check(market_id, DAY)
    [gap] = await _anomalies(container)
    async with container.session_factory.begin() as session:
        await session.execute(text("DELETE FROM candles WHERE market_id = :m AND open_time = :t"), {"m": market_id, "t": T0})

    with pytest.raises(DomainError):
        await checker.decide(gap.id, AnomalyStatus.FILLED, "Exchange maintenance")

    [gap] = await _anomalies(container)
    assert gap.status == AnomalyStatus.TO_REVIEW
