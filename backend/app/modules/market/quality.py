"""Quality checks of the 1-minute candles: gaps and suspicious candles, and the decision on each one.

Everything found goes to `data_anomalies` with status "to_review". A person then decides:
fill a gap with approximated candles, or keep things as they are.
"""

from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import DomainError, NotFoundError
from app.core.observability import observed
from app.modules.market.models import AnomalyKind, AnomalyStatus, DataAnomaly
from app.modules.market.repository import refresh_timeframes

# Missing minutes between two consecutive stored candles (details: `GapDetails`). The window also takes the last candle before
# `start`, so a gap that crosses the start of the period is found too. A gap already recorded is not added again.
_FIND_GAPS = text("""
    INSERT INTO data_anomalies (market_id, kind, start_time, end_time, details, note)
    SELECT :market_id, 'gap', prev_time + INTERVAL '1 minute', open_time - INTERVAL '1 minute',
           jsonb_build_object('missing_minutes', (EXTRACT(EPOCH FROM open_time - prev_time) / 60 - 1)::int), 'Missing candles'
    FROM (SELECT open_time, lag(open_time) OVER (ORDER BY open_time) AS prev_time
          FROM candles
          WHERE market_id = :market_id AND open_time < :end
            AND open_time >= coalesce((SELECT max(open_time) FROM candles WHERE market_id = :market_id AND open_time < :start), :start)
         ) AS t
    WHERE open_time - prev_time > INTERVAL '1 minute'
      AND NOT EXISTS (SELECT 1 FROM data_anomalies a
                      WHERE a.market_id = :market_id AND a.kind = 'gap' AND a.start_time = t.prev_time + INTERVAL '1 minute')
""")

# Big move from the previous close, very wide candle, or price moving with zero volume.
# Prices go to JSON as text (see `SuspiciousDetails`), so their exact value is kept.
_FIND_SUSPICIOUS = text("""
    INSERT INTO data_anomalies (market_id, kind, start_time, end_time, details, note)
    SELECT :market_id, 'suspicious', open_time, open_time,
           jsonb_build_object('open', open::text, 'high', high::text, 'low', low::text, 'close', close::text, 'volume', volume::text,
                              'previous_close', prev_close::text),
           'Suspicious candle'
    FROM (SELECT *, lag(close) OVER (ORDER BY open_time) AS prev_close
          FROM candles WHERE market_id = :market_id AND open_time >= :start AND open_time < :end) AS t
    WHERE ((prev_close > 0 AND abs(close / prev_close - 1) > :max_move)
           OR (close > 0 AND (high - low) / close > :max_range)
           OR (volume = 0 AND high <> low))
      AND NOT EXISTS (SELECT 1 FROM data_anomalies a
                      WHERE a.market_id = :market_id AND a.kind = 'suspicious' AND a.start_time = t.open_time)
""")

# Flat candles at the previous close, volume zero, flagged as approximated.
_FILL_GAP = text("""
    INSERT INTO candles (market_id, open_time, open, high, low, close, volume, approximated)
    SELECT :market_id, minute, prev.close, prev.close, prev.close, prev.close, 0, true
    FROM generate_series(:start, :end, INTERVAL '1 minute') AS minute,
         (SELECT close FROM candles WHERE market_id = :market_id AND open_time = :start - INTERVAL '1 minute') AS prev
    ON CONFLICT DO NOTHING
""")


class QualityChecker:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], max_move: Decimal, max_range: Decimal) -> None:
        self._session_factory = session_factory
        self._max_move = max_move
        self._max_range = max_range

    @observed(name="market.check_quality", fields=["market_id", "start", "end"])
    async def check(self, market_id: int, start: datetime, end: datetime) -> int:
        """Records the gaps and suspicious candles of [start, end), skipping the ones already recorded.

        Returns:
            How many new anomalies were found.
        """
        params = {"market_id": market_id, "start": start, "end": end}
        async with self._session_factory.begin() as session:
            gaps = await session.execute(_FIND_GAPS, params)
            odd = await session.execute(_FIND_SUSPICIOUS, {**params, "max_move": self._max_move, "max_range": self._max_range})
        return int(gaps.rowcount) + int(odd.rowcount)  # type: ignore[attr-defined]

    @observed(name="market.decide_anomaly", fields=["anomaly_id", "status"])
    async def decide(self, anomaly_id: int, status: AnomalyStatus, note: str) -> None:
        """Records the decision on an anomaly.

        Filled (gaps only): flat approximated candles at the previous close are added and the derived
        timeframes are refreshed. Kept: nothing changes in the candles.

        Raises:
            NotFoundError: The anomaly does not exist.
            DomainError: Filling something that is not a gap, or a gap without the candle before it.
        """
        async with self._session_factory.begin() as session:
            anomaly = await session.get(DataAnomaly, anomaly_id)
            if anomaly is None:
                raise NotFoundError("Anomaly not found", details={"anomaly_id": anomaly_id})
            if status is AnomalyStatus.FILLED:
                if anomaly.kind is not AnomalyKind.GAP:
                    raise DomainError("Only gaps can be filled", code="anomaly_not_fillable", details={"anomaly_id": anomaly_id})
                gap = {"market_id": anomaly.market_id, "start": anomaly.start_time, "end": anomaly.end_time}
                filled = await session.execute(_FILL_GAP, gap)
                if filled.rowcount == 0:  # type: ignore[attr-defined]
                    # The candle before the gap gives the price of the flat candles: without it nothing can be filled.
                    raise DomainError(
                        "No candle before the gap to fill it from", code="gap_not_fillable", details={"anomaly_id": anomaly_id}
                    )
            anomaly.status = status
            anomaly.note = note
            start, end = anomaly.start_time, anomaly.end_time
        if status is AnomalyStatus.FILLED:
            await refresh_timeframes(self._session_factory, start, end + timedelta(minutes=1))
