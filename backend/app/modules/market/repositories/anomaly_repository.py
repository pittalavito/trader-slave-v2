"""Queries of the `data_anomalies` table: finding gaps and suspicious candles, and filling a gap.

The three searches are hand-written SQL: window functions over millions of candles read clearer in SQL,
and they run entirely in the database without moving the candles to Python.
"""

from typing import Any, cast

from sqlalchemy import CursorResult, TextClause, select, text

from app.core.models.value_models import Period
from app.db.repository import Repository
from app.modules.market.models.enums import AnomalyStatus
from app.modules.market.repositories.models.query_params import QualityThresholds
from app.modules.market.repositories.models.tables import DataAnomaly

# Missing minutes between two consecutive stored candles (details: `GapDetails`). The window also takes the last candle before
# `start`, so a gap that crosses the start of the period is found too. A gap already recorded is not added again.
_FIND_GAPS = text("""
    INSERT INTO data_anomalies (market_id, anomaly_type, start_time, end_time, details, note)
    SELECT :market_id, 'gap', prev_time + INTERVAL '1 minute', open_time - INTERVAL '1 minute',
           jsonb_build_object('missing_minutes', (EXTRACT(EPOCH FROM open_time - prev_time) / 60 - 1)::int), 'Missing candles'
    FROM (SELECT open_time, lag(open_time) OVER (ORDER BY open_time) AS prev_time
          FROM candles
          WHERE market_id = :market_id AND open_time < :end
            AND open_time >= coalesce((SELECT max(open_time) FROM candles WHERE market_id = :market_id AND open_time < :start), :start)
         ) AS t
    WHERE open_time - prev_time > INTERVAL '1 minute'
      AND NOT EXISTS (SELECT 1 FROM data_anomalies a
                      WHERE a.market_id = :market_id AND a.anomaly_type = 'gap' AND a.start_time = t.prev_time + INTERVAL '1 minute')
""")

# Big move from the previous close, very wide candle, or price moving with zero volume.
# Prices go to JSON as text (see `SuspiciousDetails`), so their exact value is kept.
_FIND_SUSPICIOUS = text("""
    INSERT INTO data_anomalies (market_id, anomaly_type, start_time, end_time, details, note)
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
                      WHERE a.market_id = :market_id AND a.anomaly_type = 'suspicious' AND a.start_time = t.open_time)
""")

# Flat candles at the previous close, volume zero, flagged as approximated.
_FILL_GAP = text("""
    INSERT INTO candles (market_id, open_time, open, high, low, close, volume, approximated)
    SELECT :market_id, minute, prev.close, prev.close, prev.close, prev.close, 0, true
    FROM generate_series(:start, :end, INTERVAL '1 minute') AS minute,
         (SELECT close FROM candles WHERE market_id = :market_id AND open_time = :start - INTERVAL '1 minute') AS prev
    ON CONFLICT DO NOTHING
""")


class AnomalyRepository(Repository[DataAnomaly]):
    model = DataAnomaly

    async def find_gaps(self, market_id: int, period: Period) -> int:
        """Records the gaps of the period not recorded yet; returns how many."""
        return await self._run(_FIND_GAPS, {"market_id": market_id, "start": period.start, "end": period.end})

    async def find_suspicious(self, market_id: int, period: Period, thresholds: QualityThresholds) -> int:
        """Records the suspicious candles of the period not recorded yet; returns how many."""
        params = {"market_id": market_id, "start": period.start, "end": period.end, **_threshold_params(thresholds)}
        return await self._run(_FIND_SUSPICIOUS, params)

    async def page(self, market_id: int, status: AnomalyStatus, limit: int, offset: int) -> list[DataAnomaly]:
        """Anomalies of the market with this status, oldest first, skipping the first `offset`."""
        query = (
            select(DataAnomaly)
            .where(DataAnomaly.market_id == market_id, DataAnomaly.status == status)
            .order_by(DataAnomaly.start_time, DataAnomaly.id)
            .offset(offset)
            .limit(limit)
        )
        return list(await self._session.scalars(query))

    async def fill_gap(self, gap: DataAnomaly) -> int:
        """Writes flat approximated candles in the gap; returns how many (0 if the candle before the gap is missing)."""
        return await self._run(_FILL_GAP, {"market_id": gap.market_id, "start": gap.start_time, "end": gap.end_time})

    async def _run(self, statement: TextClause, params: dict[str, object]) -> int:
        result = cast(CursorResult[Any], await self._session.execute(statement, params))  # DML returns a cursor result
        return result.rowcount


def _threshold_params(thresholds: QualityThresholds) -> dict[str, object]:
    return {"max_move": thresholds.max_move, "max_range": thresholds.max_range}
