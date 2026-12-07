"""Quality checks of the 1-minute candles: gaps and suspicious candles, and the decision on each one.

Everything found goes to `data_anomalies` with status "to_review". A person then decides:
fill a gap with approximated candles, or keep things as they are.
"""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import DomainError
from app.core.models.value_models import Period
from app.core.observability import observed
from app.modules.market.models.enums import AnomalyStatus, AnomalyType
from app.modules.market.repositories.anomaly_repository import AnomalyRepository
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.market.repositories.models.query_params import QualityThresholds
from app.modules.market.repositories.models.tables import DataAnomaly


class QualityService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], thresholds: QualityThresholds) -> None:
        self._session_factory = session_factory
        self._thresholds = thresholds

    @observed(name="market.check_quality", fields=["market_id", "period"], level="info")
    async def check(self, market_id: int, period: Period) -> int:
        """Records the gaps and suspicious candles of the period, skipping the ones already recorded.

        Returns:
            How many new anomalies were found.
        """
        async with self._session_factory.begin() as session:
            anomalies = AnomalyRepository(session)
            gaps = await anomalies.find_gaps(market_id, period)
            suspicious = await anomalies.find_suspicious(market_id, period, self._thresholds)
        return gaps + suspicious

    async def list_anomalies(self, status: AnomalyStatus, limit: int) -> list[DataAnomaly]:
        """Anomalies with this status, oldest first."""
        async with self._session_factory() as session:
            return await AnomalyRepository(session).find_all(status=status, order_by=DataAnomaly.start_time, limit=limit)

    async def to_review(self, market_id: int, limit: int, offset: int) -> tuple[list[DataAnomaly], int]:
        """A page of the anomalies of the market still to review, oldest first, and how many there are in all."""
        async with self._session_factory() as session:
            anomalies = AnomalyRepository(session)
            page = await anomalies.page(market_id, AnomalyStatus.TO_REVIEW, limit, offset)
            return page, await anomalies.count(market_id=market_id, status=AnomalyStatus.TO_REVIEW)

    @observed(name="market.decide_anomaly", fields=["anomaly_id", "status"], level="info")
    async def decide(self, anomaly_id: int, status: AnomalyStatus, note: str) -> DataAnomaly:
        """Records the decision on an anomaly.

        Filled (gaps only): flat approximated candles at the previous close are added and the derived
        timeframes are refreshed. Kept: nothing changes in the candles.

        Raises:
            NotFoundError: The anomaly does not exist.
            DomainError: Filling something that is not a gap, or a gap without the candle before it,
                or an anomaly inside the locked history (code "market_locked").
        """
        async with self._session_factory.begin() as session:
            anomalies = AnomalyRepository(session)
            anomaly = await anomalies.get_one(anomaly_id)
            await _check_not_locked(session, anomaly)
            if status is AnomalyStatus.FILLED:
                await _fill(anomalies, anomaly)
            anomaly.status = status
            anomaly.note = note
            filled_period = Period(anomaly.start_time, anomaly.end_time + timedelta(minutes=1))
        if status is AnomalyStatus.FILLED:
            async with self._session_factory() as session:
                await CandleRepository(session).refresh_timeframes(filled_period)
        return anomaly


async def _check_not_locked(session: AsyncSession, anomaly: DataAnomaly) -> None:
    locked_until = (await MarketRepository(session).get_one(anomaly.market_id)).locked_until
    if locked_until is not None and anomaly.start_time < locked_until:
        raise DomainError("The anomaly is inside the locked history", code="market_locked", details={"anomaly_id": anomaly.id})


async def _fill(anomalies: AnomalyRepository, anomaly: DataAnomaly) -> None:
    details = {"anomaly_id": anomaly.id}
    if anomaly.anomaly_type is not AnomalyType.GAP:
        raise DomainError("Only gaps can be filled", code="anomaly_not_fillable", details=details)
    if await anomalies.fill_gap(anomaly) == 0:
        # The candle before the gap gives the price of the flat candles: without it nothing can be filled.
        raise DomainError("No candle before the gap to fill it from", code="gap_not_fillable", details=details)
