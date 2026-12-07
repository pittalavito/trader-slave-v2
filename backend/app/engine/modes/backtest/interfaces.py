"""What a backtest needs from whoever runs it: stored candles, a place for progress, a way to stop."""

from abc import ABC, abstractmethod
from datetime import datetime

from app.core.models.enums import Timeframe
from app.core.models.value_models import Period
from app.engine.models.market import Candle, Funding
from app.engine.modes.backtest.models.backtest_models import BacktestProgress


class CandleHistory(ABC):
    """Stored candles and funding rates (the database in the app, lists in tests)."""

    @abstractmethod
    async def minutes(self, market_id: int, period: Period) -> list[Candle]:
        """1-minute candles of the period, in time order."""

    @abstractmethod
    async def warmup(self, market_id: int, timeframe: Timeframe, before: datetime, count: int) -> list[Candle]:
        """Up to `count` candles of the timeframe closed before `before`, oldest first."""

    @abstractmethod
    async def funding(self, market_id: int, period: Period) -> list[Funding]: ...


class RunWatcher(ABC):
    """Whoever runs the backtest (the jobs queue in the app): it shows the progress and can ask to stop."""

    @abstractmethod
    async def report_progress(self, progress: BacktestProgress) -> None: ...

    @abstractmethod
    async def check_stop(self) -> None:
        """Raises the watcher's own stop signal when someone asked to stop; the runner lets it go up."""
