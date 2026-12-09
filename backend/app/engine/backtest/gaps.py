"""Minutes missing from the stored candles. They are counted for the report; a gap over 24 hours stops the run."""

from datetime import datetime, timedelta

from app.core.errors import DomainError

MINUTE = timedelta(minutes=1)
MAX_GAP = timedelta(hours=24)


class GapTracker:
    def __init__(self, market_ids: list[int], start: datetime) -> None:
        self._expected = dict.fromkeys(market_ids, start)  # next minute each market should have
        self.missing: dict[int, int] = dict.fromkeys(market_ids, 0)

    def seen(self, market_id: int, open_time: datetime) -> None:
        self._count(market_id, open_time)
        self._expected[market_id] = open_time + MINUTE

    def finish(self, end: datetime) -> None:
        for market_id in self._expected:
            self._count(market_id, end)

    def _count(self, market_id: int, until: datetime) -> None:
        gap = until - self._expected[market_id]
        if gap > MAX_GAP:
            raise DomainError(
                f"Candles of market {market_id} missing for more than 24 hours from {self._expected[market_id]:%Y-%m-%d %H:%M}",
                code="candle_gap_too_long",
                details={"market_id": market_id},
            )
        self.missing[market_id] += max(int(gap / MINUTE), 0)
