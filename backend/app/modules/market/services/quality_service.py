"""Quality checks of the 1-minute candles: gaps and suspicious candles, and the decision on each one.

Everything found goes to `data_anomalies` with status "to_review". A person then decides:
fill a gap with approximated candles, or keep things as they are.
"""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import DomainError
from app.core.observability import observed
from app.core.types import Period
from app.modules.market.repositories.anomaly_repository import AnomalyRepository
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.models.query_params import QualityThresholds
from app.modules.market.repositories.models.tables import AnomalyKind, AnomalyStatus, DataAnomaly


class QualityChecker:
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

    @observed(name="market.decide_anomaly", fields=["anomaly_id", "status"], level="info")
    async def decide(self, anomaly_id: int, status: AnomalyStatus, note: str) -> None:
        """Records the decision on an anomaly.

        Filled (gaps only): flat approximated candles at the previous close are added and the derived
        timeframes are refreshed. Kept: nothing changes in the candles.

        Raises:
            NotFoundError: The anomaly does not exist.
            DomainError: Filling something that is not a gap, or a gap without the candle before it.
        """
        async with self._session_factory.begin() as session:
            anomalies = AnomalyRepository(session)
            anomaly = await anomalies.get_one(anomaly_id)
            if status is AnomalyStatus.FILLED:
                await _fill(anomalies, anomaly)
            anomaly.status = status
            anomaly.note = note
            filled_period = Period(anomaly.start_time, anomaly.end_time + timedelta(minutes=1))
        if status is AnomalyStatus.FILLED:
            async with self._session_factory() as session:
                await CandleRepository(session).refresh_timeframes(filled_period)


async def _fill(anomalies: AnomalyRepository, anomaly: DataAnomaly) -> None:
    details = {"anomaly_id": anomaly.id}
    if anomaly.kind is not AnomalyKind.GAP:
        raise DomainError("Only gaps can be filled", code="anomaly_not_fillable", details=details)
    if await anomalies.fill_gap(anomaly) == 0:
        # The candle before the gap gives the price of the flat candles: without it nothing can be filled.
        raise DomainError("No candle before the gap to fill it from", code="gap_not_fillable", details=details)
