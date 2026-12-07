"""Runs a stored backtest run as a long job (jobs process), and saves its result.

Decisions (engine design, 4/12/2026): the run is saved only when it ends well, in one transaction, so no
half report ever looks real. Stopped by a person: status "stopped"; a gap over 24 hours or an invalid run:
status "failed" with the reason. Relaunching starts from scratch with the same snapshot. Any other error
(e.g. a strategy bug) marks the run failed and goes up: the jobs queue may try it again from scratch.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.core.errors import AppError, ValidationError
from app.core.observability import observed
from app.core.queue import RunControl, StopRequested
from app.engine.modes.backtest.models.backtest_models import BacktestResult
from app.engine.modes.backtest.runner import BacktestRunner
from app.modules.backtest.services.helpers.backtest_history import DatabaseHistory
from app.modules.backtest.services.helpers.backtest_plan import build_plan
from app.modules.backtest.services.helpers.backtest_rows import data_notes, equity_row, event_row, position_row
from app.modules.backtest.services.helpers.backtest_watcher import QueueWatcher
from app.modules.backtest.services.models.backtest_models import StoredRun
from app.modules.engine_runs.models.enums import RunStatus, RunType
from app.modules.engine_runs.repositories.equity_snapshot_repository import EquitySnapshotRepository
from app.modules.engine_runs.repositories.event_repository import EventRepository
from app.modules.engine_runs.repositories.position_repository import PositionRepository
from app.modules.engine_runs.repositories.run_repository import RunRepository
from app.modules.engine_runs.repositories.run_strategy_market_repository import RunStrategyMarketRepository
from app.modules.engine_runs.repositories.run_strategy_repository import RunStrategyRepository
from app.modules.market.repositories.market_repository import MarketRepository

STOPPED_REASON = "Stopped by a person"
UNEXPECTED_REASON = "Unexpected error: see the jobs log"


class BacktestService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], clock: Clock) -> None:
        self._session_factory = session_factory
        self._clock = clock

    @observed(name="backtest.run", fields=["run_id"], level="info")
    async def run(self, run_id: int, control: RunControl) -> None:
        """Runs the backtest of a stored run and saves it.

        Raises:
            StopRequested: Someone stopped it (the run is marked stopped first).
        """
        is_ended = False
        try:
            stored = await self._start(run_id)
            result = await self._backtest(stored, control)
            await self._save(run_id, result)
            is_ended = True
        except StopRequested:
            is_ended = await self._end(run_id, RunStatus.STOPPED, STOPPED_REASON)
            raise
        except AppError as error:
            is_ended = await self._end(run_id, RunStatus.FAILED, error.message)
        finally:
            if not is_ended:
                await self._end(run_id, RunStatus.FAILED, UNEXPECTED_REASON)

    async def _start(self, run_id: int) -> StoredRun:
        async with self._session_factory.begin() as session:
            run = await RunRepository(session).get_one(run_id)
            if run.run_type is not RunType.BACKTEST:
                raise ValidationError("Only backtest runs can be run here", code="not_a_backtest")
            run.status, run.started_at, run.error = RunStatus.RUNNING, self._clock.now(), None
            strategies = await RunStrategyRepository(session).of_run(run_id)
            markets_of = RunStrategyMarketRepository(session)
            market_ids = {row.id: await markets_of.market_ids(row.id) for row in strategies}
            markets = MarketRepository(session)
            rows = {m: await markets.get_one(m) for ids in market_ids.values() for m in ids}
            return StoredRun(run, strategies, market_ids, rows)

    async def _backtest(self, stored: StoredRun, control: RunControl) -> BacktestResult:
        plan = build_plan(stored)
        async with self._session_factory() as session:
            history = DatabaseHistory(session, {market_id: market.symbol for market_id, market in plan.markets.items()})
            return await BacktestRunner(plan, history, QueueWatcher(control)).run()

    async def _save(self, run_id: int, result: BacktestResult) -> None:
        async with self._session_factory.begin() as session:
            positions = {trade.position.position_id: position_row(run_id, trade) for trade in result.trades}
            PositionRepository(session).add_all(list(positions.values()))
            await session.flush()  # ids of the saved positions, for the events
            position_ids = {sim_id: row.id for sim_id, row in positions.items()}
            EventRepository(session).add_all([event_row(run_id, logged, position_ids) for logged in result.events])
            EquitySnapshotRepository(session).add_all([equity_row(run_id, point) for point in result.equity])
            run = await RunRepository(session).get_one(run_id)
            run.status, run.ended_at, run.data_notes = RunStatus.FINISHED, self._clock.now(), data_notes(result)

    async def _end(self, run_id: int, status: RunStatus, reason: str) -> bool:
        async with self._session_factory.begin() as session:
            run = await RunRepository(session).get(run_id)
            if run is not None:
                run.status, run.ended_at, run.error = status, self._clock.now(), reason[:1000]
        return True
