"""The market data layer of backtests: closed candles kept in memory while the minutes go by."""

from collections.abc import Iterable
from datetime import datetime
from decimal import Decimal

from app.core.models.enums import Timeframe
from app.core.models.value_models import Symbol
from app.engine.interfaces import MarketDataLayer
from app.engine.market_data.series import CandleSeries
from app.engine.models.market import Candle, CandleNeed, MarketView


class BacktestMarketData(MarketDataLayer):
    def __init__(self, symbols: dict[int, Symbol]) -> None:
        self._symbols = symbols
        self._series: dict[tuple[int, Timeframe], CandleSeries] = {}
        self._last_prices: dict[int, Decimal] = {}

    def add_series(self, market_id: int, timeframe: Timeframe, keep: int, warmup: list[Candle]) -> None:
        """Keeps the last `keep` candles of the timeframe, starting from the warm-up candles before the period."""
        self._series[(market_id, timeframe)] = CandleSeries(timeframe, keep, warmup)
        if warmup:
            self._last_prices.setdefault(market_id, warmup[-1].close)

    def add_minutes(self, minutes: dict[int, Candle]) -> None:
        for (market_id, _), series in self._series.items():
            if market_id in minutes:
                series.add_minute(minutes[market_id])
        for market_id, minute in minutes.items():
            self._last_prices[market_id] = minute.close

    def close_until(self, now: datetime) -> None:
        for series in self._series.values():
            series.close_until(now)

    def has_enough(self, market_ids: Iterable[int], needs: Iterable[CandleNeed]) -> bool:
        """Every market has all the candles the strategy asked for (warm-up done)."""
        needs = tuple(needs)
        return all(
            len(self._series[(market_id, need.timeframe)].closed(need.count)) == need.count and market_id in self._last_prices
            for market_id in market_ids
            for need in needs
        )

    async def views(self, market_ids: tuple[int, ...], needs: tuple[CandleNeed, ...], now: datetime) -> tuple[MarketView, ...]:
        return tuple(self._view(market_id, needs) for market_id in market_ids)

    def _view(self, market_id: int, needs: tuple[CandleNeed, ...]) -> MarketView:
        candles = {need.timeframe: self._series[(market_id, need.timeframe)].closed(need.count) for need in needs}
        return MarketView(market_id, self._symbols[market_id], candles, self._last_prices[market_id])
