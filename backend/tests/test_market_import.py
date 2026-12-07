from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select

from app.core.clock import SimulatedClock
from app.core.container import Container
from app.core.models.enums import MarketType
from app.core.models.value_models import Symbol
from app.engine.models.market import Candle, Funding
from app.modules.market.models.enums import AnomalyType
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.models.tables import CandleRecord, DataAnomaly, FundingRate
from app.modules.market.services.import_service import ImportService

BTC = Symbol("BTC", "USDT")
JAN = datetime(2026, 1, 1, tzinfo=UTC)
NOW = datetime(2026, 3, 10, tzinfo=UTC)


class FakeSource:
    """Returns one candle and one funding rate at the start of every requested period."""

    source = "binance"

    def __init__(self, close: str = "100.5", empty: bool = False) -> None:
        self.close = Decimal(close)
        self.empty = empty
        self.calls: list[datetime] = []

    async def fetch_candles(self, symbol: Symbol, market_type: MarketType, start: datetime, end: datetime) -> list[Candle]:
        self.calls.append(start)
        return [] if self.empty else [Candle(symbol, start, Decimal(100), Decimal(101), Decimal(99), self.close, Decimal(3))]

    async def fetch_funding(self, symbol: Symbol, start: datetime, end: datetime) -> list[Funding]:
        return [] if self.empty else [Funding(symbol, start, Decimal("0.0001"))]


def _importer(container: Container, archive: FakeSource, api: FakeSource) -> ImportService:
    assert isinstance(container.clock, SimulatedClock)
    container.clock.set(NOW)
    return ImportService(container.session_factory, archive, api, container.clock)


async def _count(container: Container, model: type[CandleRecord] | type[FundingRate] | type[DataAnomaly]) -> int:
    async with container.session_factory() as session:
        return await session.scalar(select(func.count()).select_from(model)) or 0


async def test_closed_months_from_archive_current_month_from_api(container: Container) -> None:
    archive, api = FakeSource(), FakeSource()

    written = await _importer(container, archive, api).import_history(BTC, MarketType.PERPETUAL, JAN)

    assert written == 3
    assert archive.calls == [JAN, datetime(2026, 2, 1, tzinfo=UTC)]
    assert api.calls == [datetime(2026, 3, 1, tzinfo=UTC)]
    assert await _count(container, FundingRate) == 3


async def test_month_missing_from_archive_comes_from_api(container: Container) -> None:
    archive, api = FakeSource(empty=True), FakeSource()

    await _importer(container, archive, api).import_history(BTC, MarketType.SPOT, JAN, datetime(2026, 2, 1, tzinfo=UTC))

    assert api.calls == [JAN]
    assert await _count(container, CandleRecord) == 1
    assert await _count(container, FundingRate) == 0  # no funding on spot


async def test_second_run_restarts_from_the_last_stored_month(container: Container) -> None:
    await _importer(container, FakeSource(), FakeSource()).import_history(BTC, MarketType.SPOT, JAN)
    archive, api = FakeSource(), FakeSource()

    await _importer(container, archive, api).import_history(BTC, MarketType.SPOT, JAN)

    assert archive.calls == []
    assert api.calls == [datetime(2026, 3, 1, tzinfo=UTC)]


async def test_older_start_imports_the_missing_months(container: Container) -> None:
    feb = datetime(2026, 2, 1, tzinfo=UTC)
    await _importer(container, FakeSource(), FakeSource()).import_history(BTC, MarketType.SPOT, feb)
    archive, api = FakeSource(), FakeSource()

    # The history is extended backwards: January is missing, so the whole period is imported again.
    await _importer(container, archive, api).import_history(BTC, MarketType.SPOT, JAN)

    assert archive.calls == [JAN, feb]
    assert api.calls == [datetime(2026, 3, 1, tzinfo=UTC)]
    assert await _count(container, CandleRecord) == 3


async def test_changed_candle_is_overwritten_and_recorded(container: Container) -> None:
    end = datetime(2026, 2, 1, tzinfo=UTC)
    await _importer(container, FakeSource(close="100.5"), FakeSource()).import_history(BTC, MarketType.SPOT, JAN, end)
    await _importer(container, FakeSource(close="100.50"), FakeSource()).import_history(BTC, MarketType.SPOT, JAN, end)
    assert await _count(container, DataAnomaly) == 0  # same value, different writing

    await _importer(container, FakeSource(close="105"), FakeSource()).import_history(BTC, MarketType.SPOT, JAN, end)

    async with container.session_factory() as session:
        anomaly = await session.scalar(select(DataAnomaly))
        candle = await session.scalar(select(CandleRecord))
    assert anomaly is not None and candle is not None
    assert anomaly.anomaly_type == AnomalyType.CORRECTED
    assert anomaly.details["old"]["close"] == "100.5"  # the equal re-import did not rewrite the stored candle
    assert anomaly.details["new"]["close"] == "105"
    assert candle.close == Decimal(105)


async def test_upsert_rewrites_only_changed_candles(container: Container) -> None:
    await _importer(container, FakeSource(), FakeSource()).import_history(BTC, MarketType.SPOT, JAN, datetime(2026, 2, 1, tzinfo=UTC))
    async with container.session_factory() as session:
        market_id = await session.scalar(select(CandleRecord.market_id))
    assert market_id is not None
    same = [Candle(BTC, JAN, Decimal(100), Decimal(101), Decimal(99), Decimal("100.50"), Decimal(3))]
    changed = [Candle(BTC, JAN, Decimal(100), Decimal(101), Decimal(99), Decimal(104), Decimal(3))]
    async with container.session_factory.begin() as session:
        assert await CandleRepository(session).upsert(market_id, same) == 0  # equal values: nothing rewritten
        assert await CandleRepository(session).upsert(market_id, changed) == 1
