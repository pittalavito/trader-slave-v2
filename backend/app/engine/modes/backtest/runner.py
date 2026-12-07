"""Runs a backtest: the same strategy cycle as live, minute by minute on the stored candles.

For every minute, in this order: the simulated book processes the 1-minute candles (fills, stops,
liquidations), funding due at the minute close is paid, the candles go into the series, and every strategy
whose timeframe closes runs its cycle (in the order the strategies were added). Orders sent by a cycle
fill from the next minute. A strategy starts only when its warm-up candles are complete.

Candles are read one day at a time; progress and stop requests are checked once per day. Nothing is
saved here: the result is handed back and saved only if the run ends well.
"""

from collections.abc import Iterator
from datetime import datetime, timedelta

from app.core.models.enums import Timeframe
from app.core.models.value_models import Period
from app.engine.cycle import StrategyCycle
from app.engine.execution.simulated.book import SimulatedBook
from app.engine.market_data.backtest import BacktestMarketData
from app.engine.market_data.series import MINUTE, is_bucket_close
from app.engine.models.cycle_models import CycleLayers
from app.engine.models.market import Candle, Funding
from app.engine.modes.backtest.gaps import GapTracker
from app.engine.modes.backtest.interfaces import CandleHistory, RunWatcher
from app.engine.modes.backtest.memory_log import MemoryLog
from app.engine.modes.backtest.models.backtest_models import BacktestPlan, BacktestProgress, BacktestResult, BacktestStrategy
from app.engine.risk.brakes import Brakes
from app.engine.risk.sizing import RiskSizing

DAY = timedelta(days=1)


class BacktestRunner:
    def __init__(self, plan: BacktestPlan, history: CandleHistory, watcher: RunWatcher) -> None:
        self._plan = plan
        self._history = history
        self._watcher = watcher
        self._log = MemoryLog()
        capitals = {s.setup.run_strategy_id: s.capital for s in plan.strategies}
        self._book = SimulatedBook({m: market.setup for m, market in plan.markets.items()}, capitals, self._log, plan.period.start)
        self._market_data = BacktestMarketData({m: market.symbol for m, market in plan.markets.items()})
        self._cycles = [(strategy, StrategyCycle(strategy.setup, strategy.strategy, self._layers())) for strategy in plan.strategies]
        self._gaps = GapTracker(list(plan.markets), plan.period.start)
        self._result = BacktestResult(first_cycles={s.setup.run_strategy_id: None for s in plan.strategies})
        self._closed_count = 0

    async def run(self) -> BacktestResult:
        """Lets the watcher's stop signal go up when stopped, DomainError on a gap over 24 hours; a strategy error goes up as it is."""
        await self._load_warmup()
        days = list(_days(self._plan.period))
        for number, day in enumerate(days):
            await self._watcher.check_stop()
            await self._watcher.report_progress(BacktestProgress(number, len(days), f"{day.start:%Y-%m-%d}", self._closed_count))
            await self._run_day(day)
        self._gaps.finish(self._plan.period.end)
        await self._book.close_all()
        self._snapshot()
        return self._finish()

    def _layers(self) -> CycleLayers:
        plan = self._plan
        limits = {s.setup.run_strategy_id: s.limits for s in plan.strategies}
        rules = {m: market.rules for m, market in plan.markets.items()}
        sizing = RiskSizing(limits, rules, plan.portfolio.leverage_cap)
        risk = Brakes(self._book, limits, plan.portfolio)
        return CycleLayers(self._market_data, risk, sizing, self._book, self._book, self._log)

    async def _load_warmup(self) -> None:
        """For every market and timeframe, the largest count any strategy asked for, read from before the period."""
        wanted: dict[tuple[int, Timeframe], int] = {}
        for strategy in self._plan.strategies:
            for market_id in strategy.setup.market_ids:
                for need in strategy.strategy.needs:
                    key = (market_id, need.timeframe)
                    wanted[key] = max(wanted.get(key, 0), need.count)
        for (market_id, timeframe), count in wanted.items():
            warmup = await self._history.warmup(market_id, timeframe, self._plan.period.start, count)
            self._market_data.add_series(market_id, timeframe, count, warmup)

    async def _run_day(self, day: Period) -> None:
        minutes = {m: {c.open_time: c for c in await self._history.minutes(m, day)} for m in self._plan.markets}
        funding = sorted(
            [(rate, m) for m in self._plan.markets for rate in await self._history.funding(m, day)], key=lambda item: item[0].time
        )
        for open_time in _minutes(day):
            candles = {m: by_time[open_time] for m, by_time in minutes.items() if open_time in by_time}
            await self._run_minute(open_time, candles, funding)

    async def _run_minute(self, open_time: datetime, candles: dict[int, Candle], funding: list[tuple[Funding, int]]) -> None:
        close = open_time + MINUTE
        for market_id, candle in candles.items():
            self._gaps.seen(market_id, candle.open_time)
        await self._book.on_minute(candles)
        while funding and funding[0][0].time <= close:
            rate, market_id = funding.pop(0)
            await self._book.on_funding(market_id, rate.rate, rate.time)
        self._market_data.add_minutes(candles)
        self._market_data.close_until(close)
        closed_now = sum(len(self._book.closed_trades(s.setup.run_strategy_id)) for s in self._plan.strategies)
        if closed_now != self._closed_count or close.minute == 0:
            self._closed_count = closed_now
            self._snapshot()
        for strategy, cycle in self._cycles:
            if is_bucket_close(close, strategy.timeframe) and self._is_ready(strategy, close):
                await cycle.run(close)

    def _is_ready(self, strategy: BacktestStrategy, close: datetime) -> bool:
        strategy_id = strategy.setup.run_strategy_id
        if self._result.first_cycles[strategy_id] is not None:
            return True
        if not self._market_data.has_enough(strategy.setup.market_ids, strategy.strategy.needs):
            return False
        self._result.first_cycles[strategy_id] = close
        return True

    def _snapshot(self) -> None:
        for strategy in self._plan.strategies:
            self._result.equity.append(self._book.equity_point(strategy.setup.run_strategy_id))
        self._result.equity.append(self._book.equity_point(None))

    def _finish(self) -> BacktestResult:
        self._result.events = self._log.events
        self._result.trades = [trade for s in self._plan.strategies for trade in self._book.closed_trades(s.setup.run_strategy_id)]
        self._result.missing_minutes = self._gaps.missing
        return self._result


def _days(period: Period) -> Iterator[Period]:
    start = period.start
    while start < period.end:
        end = min(start.replace(hour=0, minute=0, second=0, microsecond=0) + DAY, period.end)
        yield Period(start, end)
        start = end


def _minutes(day: Period) -> Iterator[datetime]:
    moment = day.start
    while moment < day.end:
        yield moment
        moment += MINUTE
