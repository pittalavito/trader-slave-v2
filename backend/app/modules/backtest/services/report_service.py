"""Reading backtests for the admin page: the list of runs with their progress, and the report of one run.

The report numbers are recomputed from the saved positions and equity every time (see report_metrics).
"""

from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.models.enums import Timeframe
from app.core.models.value_models import Period, Symbol
from app.engine.models.enums import EventType
from app.modules.backtest.controllers.models.responses import (
    BlockedReasonResponse,
    EventResponse,
    MarketNameResponse,
    MetricsResponse,
    ReportResponse,
    RunResponse,
    StrategyParamResponse,
    StrategyReportResponse,
    StrategySpecResponse,
    TradeResponse,
)
from app.modules.backtest.services.helpers import report_breakdown, report_config, report_metrics
from app.modules.backtest.services.models.report_models import EquityValue, RunRows
from app.modules.cost_profiles.repositories.cost_profile_repository import CostProfileRepository
from app.modules.engine_runs.models.enums import RunType
from app.modules.engine_runs.repositories.equity_snapshot_repository import EquitySnapshotRepository
from app.modules.engine_runs.repositories.event_repository import EventRepository
from app.modules.engine_runs.repositories.models.tables import EngineEquitySnapshot, EngineRun, EngineRunStrategy
from app.modules.engine_runs.repositories.position_repository import PositionRepository
from app.modules.engine_runs.repositories.run_repository import RunRepository
from app.modules.engine_runs.repositories.run_strategy_market_repository import RunStrategyMarketRepository
from app.modules.engine_runs.repositories.run_strategy_repository import RunStrategyRepository
from app.modules.jobs.repositories.job_repository import JobRepository
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.strategies.registry import STRATEGIES

MAX_REPORT_EVENTS = 2000  # the report lists the first ones; the rest stay in the table
HOUR = timedelta(hours=1)


class ReportService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def runs(self, limit: int) -> list[RunResponse]:
        """The latest backtests, newest first."""
        async with self._session_factory() as session:
            return [await _run_out(session, run) for run in await RunRepository(session).latest(RunType.BACKTEST, limit)]

    @staticmethod
    def strategies() -> list[StrategySpecResponse]:
        """The strategies the engine knows, by name, with their parameters."""
        return [
            StrategySpecResponse(
                name=spec.name, params=[StrategyParamResponse.model_validate(param, from_attributes=True) for param in spec.params]
            )
            for spec in sorted(STRATEGIES.values(), key=lambda spec: spec.name)
        ]

    async def report(self, run_id: int) -> ReportResponse:
        """The full report of one backtest (numbers only once it has finished).

        Raises:
            NotFoundError: No such run.
        """
        async with self._session_factory() as session:
            rows = await _read_rows(session, run_id)
            equity = await EquitySnapshotRepository(session).series(run_id, None)
            buy_hold = await _buy_and_hold(session, rows, [point.time for point in equity])
            events = await EventRepository(session).of_run(run_id, MAX_REPORT_EVENTS + 1)
            blocked = await EventRepository(session).reason_counts(run_id, EventType.ENTRY_BLOCKED)
            strategies = [await _strategy_report(session, rows, item) for item in rows.strategies]
            run_out = await _run_out(session, rows.run)
            profile_id = await _cost_profile_id(session, rows)
        return ReportResponse(
            run=run_out,
            config=report_config.run_config(rows, profile_id),
            metrics=_run_metrics(rows, equity, buy_hold),
            strategies=strategies,
            markets=[MarketNameResponse(id=m.id, symbol=m.symbol, market_type=m.market_type) for m in rows.markets.values()],
            missing_minutes={int(key): value for key, value in rows.run.data_notes.get("missing_minutes", {}).items()},
            equity=report_metrics.equity_line(_points(equity), buy_hold),
            trades=[TradeResponse.model_validate(position, from_attributes=True) for position in rows.positions],
            events=[EventResponse.model_validate(event, from_attributes=True) for event in events[:MAX_REPORT_EVENTS]],
            is_events_cut=len(events) > MAX_REPORT_EVENTS,
            close_reasons=report_breakdown.close_reasons(rows.positions),
            blocked_reasons=[BlockedReasonResponse(reason=item.reason, count=item.count) for item in blocked],
        )


async def _read_rows(session: AsyncSession, run_id: int) -> RunRows:
    run = await RunRepository(session).get_one(run_id)
    strategies = await RunStrategyRepository(session).of_run(run_id)
    links = RunStrategyMarketRepository(session)
    market_ids = {row.id: await links.market_ids(row.id) for row in strategies}
    markets_repository = MarketRepository(session)
    markets = {m: await markets_repository.get_one(m) for ids in market_ids.values() for m in ids}
    positions = await PositionRepository(session).of_run(run_id)
    return RunRows(run, strategies, market_ids, markets, positions)


async def _cost_profile_id(session: AsyncSession, rows: RunRows) -> int | None:
    """The profile the run costs came from, if it still exists; older runs are matched by the profile name."""
    profiles = CostProfileRepository(session)
    saved_id = rows.run.settings.get("cost_profile_id")
    profile = await profiles.get(saved_id) if saved_id is not None else None
    if profile is None and rows.strategies:
        profile = await profiles.find_one(name=rows.strategies[0].costs["profile_name"])
    return None if profile is None else profile.id


def _run_metrics(rows: RunRows, equity: list[EngineEquitySnapshot], buy_hold: dict[datetime, Decimal]) -> MetricsResponse | None:
    if not equity:
        return None
    result = report_metrics.metrics(rows.run.starting_capital, rows.positions, _points(equity))
    last_value = buy_hold.get(equity[-1].time)
    if last_value is not None:
        result.buy_hold_return = (last_value - rows.run.starting_capital) / rows.run.starting_capital
    return result


async def _strategy_report(session: AsyncSession, rows: RunRows, strategy: EngineRunStrategy) -> StrategyReportResponse:
    equity = await EquitySnapshotRepository(session).series(rows.run.id, strategy.id)
    positions = [position for position in rows.positions if position.run_strategy_id == strategy.id]
    capital = rows.run.starting_capital * strategy.capital_share
    first_cycles = rows.run.data_notes.get("first_cycles", {})
    return StrategyReportResponse(
        run_strategy_id=strategy.id,
        strategy=strategy.strategy,
        timeframe=strategy.timeframe,
        market_ids=rows.market_ids[strategy.id],
        params=strategy.params,
        metrics=report_metrics.metrics(capital, positions, _points(equity)),
        first_cycle=first_cycles.get(str(strategy.id)),
    )


async def _buy_and_hold(session: AsyncSession, rows: RunRows, times: list[datetime]) -> dict[datetime, Decimal]:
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


async def _run_out(session: AsyncSession, run: EngineRun) -> RunResponse:
    job = None if run.job_id is None else await JobRepository(session).get(run.job_id)
    last = await EquitySnapshotRepository(session).last_total(run.id)
    strategies = await RunStrategyRepository(session).of_run(run.id)
    return RunResponse(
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


def _points(equity: list[EngineEquitySnapshot]) -> list[EquityValue]:
    return [EquityValue(row.time, row.equity) for row in equity]
