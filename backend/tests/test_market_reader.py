from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.cli import parse_args
from app.core.container import Container
from app.core.errors import NotFoundError
from app.core.models.enums import MarketType, Timeframe
from app.core.models.value_models import MarketRef, Period, Symbol
from app.engine.models.market import Candle, Funding
from app.modules.market.models.enums import AnomalyType
from app.modules.market.repositories.anomaly_repository import AnomalyRepository
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.funding_repository import FundingRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.market.repositories.models.tables import DataAnomaly
from app.modules.market.services.reader_service import ReaderService, complete_candles

BTC = Symbol("BTC", "USDT")
T0 = datetime(2026, 1, 1, tzinfo=UTC)
MARKET = MarketRef("binance", MarketType.PERPETUAL, BTC)


async def _store(container: Container, minutes: int) -> int:
    candles = [Candle(BTC, T0 + timedelta(minutes=i), Decimal(i), Decimal(i), Decimal(i), Decimal(i), Decimal(1)) for i in range(minutes)]
    async with container.session_factory.begin() as session:
        market_id = await MarketRepository(session).get_or_create(MARKET)
        await CandleRepository(session).upsert(market_id, candles)
        await FundingRepository(session).upsert(market_id, [Funding(BTC, T0, Decimal("0.0001"))])
        await session.execute(text("UPDATE candles SET approximated = true WHERE open_time = :t"), {"t": T0})
        AnomalyRepository(session).add(DataAnomaly(market_id=market_id, anomaly_type=AnomalyType.GAP, start_time=T0, end_time=T0))
    async with container.session_factory() as session:
        await CandleRepository(session).refresh_timeframes(Period(T0, T0 + timedelta(minutes=minutes)))
    return market_id


async def test_candles_come_in_blocks_in_time_order(container: Container) -> None:
    await _store(container, 90)
    reader = ReaderService(container.session_factory)

    blocks = [b async for b in reader.candles(MARKET, Timeframe.M1, Period(T0, T0 + timedelta(hours=2)), timedelta(minutes=40))]

    assert [len(b) for b in blocks] == [40, 40, 10]
    assert blocks[0][0].approximated is True
    assert blocks[2][-1].open_time == T0 + timedelta(minutes=89)


async def test_derived_timeframe_is_read_from_its_view(container: Container) -> None:
    await _store(container, 90)
    reader = ReaderService(container.session_factory)

    [hours] = [b async for b in reader.candles(MARKET, Timeframe.H1, Period(T0, T0 + timedelta(days=1)))]

    assert [(c.open_time, c.open, c.close, c.volume) for c in hours] == [
        (T0, Decimal(0), Decimal(59), Decimal(60)),
        (T0 + timedelta(hours=1), Decimal(60), Decimal(89), Decimal(30)),
    ]
    assert hours[0].approximated is True


async def test_candle_not_finished_at_the_end_of_the_period_is_left_out(container: Container) -> None:
    await _store(container, 90)
    reader = ReaderService(container.session_factory)

    # Until 01:30: the 01:00-02:00 hour is not finished yet.
    [hours] = [b async for b in reader.candles(MARKET, Timeframe.H1, Period(T0, T0 + timedelta(minutes=90)))]

    assert [c.open_time for c in hours] == [T0]


async def test_funding_and_summary(container: Container) -> None:
    market_id = await _store(container, 3)
    reader = ReaderService(container.session_factory)

    assert await reader.funding("binance", BTC, Period(T0, T0 + timedelta(days=1))) == [Funding(BTC, T0, Decimal("0.0001"))]
    [summary] = await reader.summary()
    assert (summary.market_id, summary.market_type, summary.candles, summary.gaps_to_review) == (market_id, MarketType.PERPETUAL, 3, 1)
    assert (summary.first_time, summary.last_time) == (T0, T0 + timedelta(minutes=2))


async def test_unknown_market_is_not_found(container: Container) -> None:
    reader = ReaderService(container.session_factory)

    with pytest.raises(NotFoundError):
        await reader.funding("binance", Symbol("DOGE", "USDT"), Period(T0, T0))


def test_cli_import_defaults_to_all_markets() -> None:
    args = parse_args(["import", "--since", "2021-12-01"])
    assert (args.command, args.since, args.symbol, args.type) == ("import", "2021-12-01", None, None)


def test_complete_candles_drops_the_one_still_open() -> None:
    hour = timedelta(hours=1)
    candles = [Candle(BTC, T0 + i * hour, Decimal(1), Decimal(1), Decimal(1), Decimal(1), Decimal(1)) for i in range(2)]

    # Until 01:30 the 01:00-02:00 candle is still open; until 02:00 it is closed.
    assert complete_candles(candles, Timeframe.H1, Period(T0, T0 + timedelta(minutes=90))) == candles[:1]
    assert complete_candles(candles, Timeframe.H1, Period(T0, T0 + 2 * hour)) == candles
