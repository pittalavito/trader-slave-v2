"""Reading backtests for the admin page: the list of runs with their progress, and the report of one run.

The report numbers are recomputed from the saved positions and equity every time (see report_metrics).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.types import Period, Symbol, Timeframe
from app.modules.backtest.schemas import (
    CostProfileOut,
    EventOut,
    MarketNameOut,
    MetricsOut,
    ReportOut,
    RunOut,
    StrategyReportOut,
    TradeOut,
)
from app.modules.backtest.services import report_metrics
from app.modules.backtest.services.report_metrics import EquityPoint
from app.modules.engine_runs.repositories.cost_profile_repository import CostProfileRepository
from app.modules.engine_runs.repositories.equity_snapshot_repository import EquitySnapshotRepository
from app.modules.engine_runs.repositories.event_repository import EventRepository
from app.modules.engine_runs.repositories.models.tables import EngineEquitySnapshot, EnginePosition, EngineRun, EngineRunStrategy, RunKind
from app.modules.engine_runs.repositories.position_repository import PositionRepository
from app.modules.engine_runs.repositories.run_repository import RunRepository
from app.modules.engine_runs.repositories.run_strategy_market_repository import RunStrategyMarketRepository
from app.modules.engine_runs.repositories.run_strategy_repository import RunStrategyRepository
from app.modules.jobs.repositories.job_repository import JobRepository
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.market.repositories.models.tables import Market
from app.modules.strategies.registry import STRATEGIES

MAX_REPORT_EVENTS = 2000  # the report lists the first ones; the rest stay in the table
HOUR = timedelta(hours=1)


@dataclass(frozen=True, slots=True)
class _RunRows:
    run: EngineRun
    strategies: list[EngineRunStrategy]
    market_ids: dict[int, list[int]]  # by run strategy
    markets: dict[int, Market]
    positions: list[EnginePosition]


class BacktestReports:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def runs(self, limit: int) -> list[RunOut]:
        """The latest backtests, newest first."""
        async with self._session_factory() as session:
            return [await _run_out(session, run) for run in await RunRepository(session).latest(RunKind.BACKTEST, limit)]

    async def cost_profiles(self) -> list[CostProfileOut]:
        async with self._session_factory() as session:
            return [CostProfileOut.from_profile(profile) for profile in await CostProfileRepository(session).all_by_name()]

    @staticmethod
    def strategy_names() -> list[str]:
        return sorted(STRATEGIES)

    async def report(self, run_id: int) -> ReportOut:
        """The full report of one backtest (numbers only once it has finished).

        Raises:
            NotFoundError: No such run.
        """
        async with self._session_factory() as session:
            rows = await _read_rows(session, run_id)
            equity = await EquitySnapshotRepository(session).series(run_id, None)
            buy_hold = await _buy_and_hold(session, rows, [point.time for point in equity])
            events = await EventRepository(session).of_run(run_id, MAX_REPORT_EVENTS + 1)
            strategies = [await _strategy_report(session, rows, item) for item in rows.strategies]
            run_out = await _run_out(session, rows.run)
        return ReportOut(
            run=run_out,
            metrics=_run_metrics(rows, equity, buy_hold),
            strategies=strategies,
            markets=[MarketNameOut(id=m.id, symbol=m.symbol, market_type=m.market_type) for m in rows.markets.values()],
            missing_minutes={int(key): value for key, value in rows.run.data_notes.get("missing_minutes", {}).items()},
            equity=report_metrics.equity_line(_points(equity), buy_hold),
            trades=[TradeOut.model_validate(position, from_attributes=True) for position in rows.positions],
            events=[EventOut.model_validate(event, from_attributes=True) for event in events[:MAX_REPORT_EVENTS]],
            is_events_cut=len(events) > MAX_REPORT_EVENTS,
        )


async def _read_rows(session: AsyncSession, run_id: int) -> _RunRows:
    run = await RunRepository(session).get_one(run_id)
    strategies = await RunStrategyRepository(session).of_run(run_id)
    links = RunStrategyMarketRepository(session)
    market_ids = {row.id: await links.market_ids(row.id) for row in strategies}
    markets_repository = MarketRepository(session)
    markets = {m: await markets_repository.get_one(m) for ids in market_ids.values() for m in ids}
    positions = await PositionRepository(session).of_run(run_id)
    return _RunRows(run, strategies, market_ids, markets, positions)


def _run_metrics(rows: _RunRows, equity: list[EngineEquitySnapshot], buy_hold: dict[datetime, Decimal]) -> MetricsOut | None:
    if not equity:
        return None
    result = report_metrics.metrics(rows.run.starting_capital, rows.positions, _points(equity))
    last_value = buy_hold.get(equity[-1].time)
    if last_value is not None:
        result.buy_hold_return = (last_value - rows.run.starting_capital) / rows.run.starting_capital
    return result


async def _strategy_report(session: AsyncSession, rows: _RunRows, strategy: EngineRunStrategy) -> StrategyReportOut:
    equity = await EquitySnapshotRepository(session).series(rows.run.id, strategy.id)
    positions = [position for position in rows.positions if position.run_strategy_id == strategy.id]
    capital = rows.run.starting_capital * strategy.capital_share
    first_cycles = rows.run.data_notes.get("first_cycles", {})
    return StrategyReportOut(
        run_strategy_id=strategy.id,
        strategy=strategy.strategy,
        timeframe=strategy.timeframe,
        market_ids=rows.market_ids[strategy.id],
        metrics=report_metrics.metrics(capital, positions, _points(equity)),
        first_cycle=first_cycles.get(str(strategy.id)),
    )


async def _buy_and_hold(session: AsyncSession, rows: _RunRows, times: list[datetime]) -> dict[datetime, Decimal]:
    """Value of the capital split equally among the run coins and held, from the hourly closes."""
    run = rows.run
    if not times or run.period_start is None or run.period_end is None:
        return {}
    candles = CandleRepository(session)
    period = Period(run.period_start, run.period_end)
    closes_by_market: list[dict[datetime, Decimal]] = []
    for market in rows.markets.values():
        hourly = await candles.read(market.id, Symbol.parse(market.symbol), Timeframe.H1, period)
        closes_by_market.append({candle.open_time + HOUR: candle.close for candle in hourly})
    if not all(closes_by_market):
        return {}
    return report_metrics.buy_and_hold(run.starting_capital, closes_by_market, times)


async def _run_out(session: AsyncSession, run: EngineRun) -> RunOut:
    job = None if run.job_id is None else await JobRepository(session).get(run.job_id)
    last = await EquitySnapshotRepository(session).last_total(run.id)
    strategies = await RunStrategyRepository(session).of_run(run.id)
    return RunOut(
        id=run.id,
        name=run.name,
        status=run.status,
        period_start=run.period_start,
        period_end=run.period_end,
        starting_capital=run.starting_capital,
        currency=run.currency,
        final_equity=None if last is None else last.equity,
        strategies=[f"{item.strategy} {item.timeframe.value}" for item in strategies],
        slippage_multiplier=Decimal(run.settings["slippage_multiplier"]),
        progress_done=0 if job is None else job.progress_done,
        progress_total=0 if job is None else job.progress_total,
        progress_label=None if job is None else job.progress_label,
        error=run.error,
        created_at=run.created_at,
        started_at=run.started_at,
        ended_at=run.ended_at,
    )


def _points(equity: list[EngineEquitySnapshot]) -> list[EquityPoint]:
    return [EquityPoint(row.time, row.equity) for row in equity]
