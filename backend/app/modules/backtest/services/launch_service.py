"""Launching, stopping and deleting backtests from the admin page.

A launch saves the run with the full snapshot (strategies, markets, period, a copy of the cost profile, the
slippage multiplier, leverage cap and brakes) and queues the "backtest" job in the same transaction.
"""

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.core.errors import DomainError, ValidationError
from app.core.models.enums import MarketType
from app.core.observability import observed
from app.modules.backtest.controllers.models.requests import BacktestRequest, StrategyRequest
from app.modules.backtest.services.models.backtest_models import BACKTEST, BacktestJob
from app.modules.cost_profiles.repositories.cost_profile_repository import CostProfileRepository
from app.modules.cost_profiles.repositories.models.tables import CostProfile
from app.modules.engine_runs.models.enums import RunStatus, RunType
from app.modules.engine_runs.repositories.models.columns import CostSnapshot, RunSettings
from app.modules.engine_runs.repositories.models.tables import EngineRun, EngineRunStrategy
from app.modules.engine_runs.repositories.run_repository import RunRepository
from app.modules.engine_runs.repositories.run_strategy_market_repository import RunStrategyMarketRepository
from app.modules.engine_runs.repositories.run_strategy_repository import RunStrategyRepository
from app.modules.jobs.services.job_service import JobService
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.strategies.registry import build_strategy, resolve_params

# The app leverage cap: it moves to the admin Impostazioni page (a DB setting) with the settings work.
LEVERAGE_CAP = 3
ACTIVE_STATUSES = (RunStatus.QUEUED, RunStatus.RUNNING)


class LaunchService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], jobs: JobService, clock: Clock, code_version: str) -> None:
        self._session_factory = session_factory
        self._jobs = jobs
        self._clock = clock
        self._code_version = code_version

    @observed(name="backtest.launch", level="info")
    async def launch(self, request: BacktestRequest, user_id: int) -> int:
        """Saves the run and queues its job; returns the run id.

        Raises:
            ValidationError: Period in the future, unknown strategy or parameters, leverage over the cap or not 1x on
                spot, a market of another type than the cost profile.
            NotFoundError: No such cost profile or market.
        """
        _check_period(request.period_end, self._clock.now().date())
        async with self._session_factory.begin() as session:
            profile = await CostProfileRepository(session).get_one(request.cost_profile_id)
            for item in request.strategies:
                await _check_strategy(session, item, profile.market_type)
            run = self._new_run(request, user_id)
            RunRepository(session).add(run)
            await session.flush()
            await _add_strategies(session, run.id, request.strategies, _snapshot(profile))
            job = await self._jobs.submit_in(session, BACKTEST, BacktestJob(run_id=run.id))
            run.job_id = job.id
            return run.id

    @observed(name="backtest.rerun", fields=["run_id"], level="info")
    async def rerun(self, run_id: int, name: str, user_id: int) -> int:
        """Launches a run again with the same snapshot (costs included) and today's code; returns the new run id.

        Raises:
            NotFoundError: No such run.
        """
        async with self._session_factory.begin() as session:
            source = await RunRepository(session).get_one(run_id)
            run = EngineRun(
                run_type=RunType.BACKTEST,
                created_by=user_id,
                name=name,
                starting_capital=source.starting_capital,
                currency=source.currency,
                period_start=source.period_start,
                period_end=source.period_end,
                code_version=self._code_version,
                settings=source.settings.copy(),
            )
            RunRepository(session).add(run)
            await session.flush()
            await _copy_strategies(session, source.id, run.id)
            job = await self._jobs.submit_in(session, BACKTEST, BacktestJob(run_id=run.id))
            run.job_id = job.id
            return run.id

    @observed(name="backtest.stop", fields=["run_id"], level="info")
    async def stop(self, run_id: int) -> None:
        """Asks the job to stop: a waiting run at once, a running one at the end of the day it is reading.

        Raises:
            NotFoundError: No such run.
            DomainError: The run is not waiting or running (code "run_not_active").
        """
        async with self._session_factory.begin() as session:
            run = await RunRepository(session).get_one(run_id)
            if run.status not in ACTIVE_STATUSES or run.job_id is None:
                raise DomainError("The backtest is not waiting or running", code="run_not_active", details={"id": run_id})
            job = await self._jobs.request_stop(BACKTEST, run.job_id)
            if job.is_finished:  # it was still waiting: the job will never start, so the run ends here
                run.status, run.ended_at, run.error = RunStatus.STOPPED, self._clock.now(), "Stopped by a person"

    @observed(name="backtest.delete", fields=["run_id"], level="info")
    async def delete(self, run_id: int) -> None:
        """Deletes a run that is not waiting or running, with all its rows.

        Raises:
            NotFoundError: No such run.
            DomainError: The run is still waiting or running (code "run_active").
        """
        async with self._session_factory.begin() as session:
            runs = RunRepository(session)
            run = await runs.get_one(run_id)
            if run.status in ACTIVE_STATUSES:
                raise DomainError("Stop the backtest before deleting it", code="run_active", details={"id": run_id})
            await runs.delete(run_id)

    def _new_run(self, request: BacktestRequest, user_id: int) -> EngineRun:
        settings: RunSettings = {
            "slippage_multiplier": str(request.slippage_multiplier),
            "leverage_cap": str(LEVERAGE_CAP),
            "daily_loss_limit": None if request.daily_loss_limit is None else str(request.daily_loss_limit),
            "max_open_positions": request.max_open_positions,
            "cost_profile_id": request.cost_profile_id,
        }
        return EngineRun(
            run_type=RunType.BACKTEST,
            created_by=user_id,
            name=request.name,
            starting_capital=request.starting_capital,
            currency=request.currency,
            period_start=_day_start(request.period_start),
            period_end=_day_start(request.period_end + timedelta(days=1)),  # the last day is included
            code_version=self._code_version,
            settings=settings,
        )


def _check_period(period_end: date, today: date) -> None:
    if period_end >= today:
        raise ValidationError("A backtest must end before today", code="period_not_past")


async def _check_strategy(session: AsyncSession, item: StrategyRequest, market_type: MarketType) -> None:
    build_strategy(item.strategy, item.params, item.timeframe)  # unknown name or bad parameters raise here, not in the job
    if item.leverage > LEVERAGE_CAP:
        raise ValidationError(f"Leverage cannot exceed {LEVERAGE_CAP}x", code="leverage_out_of_range")
    if market_type is MarketType.SPOT and item.leverage != 1:
        raise ValidationError("Spot strategies use 1x leverage", code="leverage_out_of_range")
    markets = MarketRepository(session)
    for market_id in item.market_ids:
        if (await markets.get_one(market_id)).market_type is not market_type:
            raise ValidationError("Every market must be of the cost profile type", code="market_type_mismatch", details={"id": market_id})


async def _add_strategies(session: AsyncSession, run_id: int, items: list[StrategyRequest], costs: CostSnapshot) -> None:
    strategies = RunStrategyRepository(session)
    links = RunStrategyMarketRepository(session)
    for item in items:
        row = EngineRunStrategy(
            run_id=run_id,
            strategy=item.strategy,
            timeframe=item.timeframe,
            capital_share=item.capital_share,
            params=resolve_params(item.strategy, item.params),  # every value, defaults included, as the run uses them
            risk_per_trade=item.risk_per_trade,
            leverage=item.leverage,
            daily_loss_limit=item.daily_loss_limit,
            costs=costs,
        )
        strategies.add(row)
        await session.flush()
        links.add_markets(row.id, sorted(set(item.market_ids)))


async def _copy_strategies(session: AsyncSession, source_id: int, run_id: int) -> None:
    strategies = RunStrategyRepository(session)
    links = RunStrategyMarketRepository(session)
    for item in await strategies.of_run(source_id):
        row = EngineRunStrategy(
            run_id=run_id,
            strategy=item.strategy,
            timeframe=item.timeframe,
            capital_share=item.capital_share,
            params=resolve_params(item.strategy, item.params),  # parameters added since the source run get their defaults, saved as used
            risk_per_trade=item.risk_per_trade,
            leverage=item.leverage,
            daily_loss_limit=item.daily_loss_limit,
            costs=item.costs,
        )
        strategies.add(row)
        await session.flush()
        links.add_markets(row.id, await links.market_ids(item.id))


def _snapshot(profile: CostProfile) -> CostSnapshot:
    return {
        "profile_name": profile.name,
        "market_type": profile.market_type.value,
        "maker_fee": str(profile.maker_fee),
        "taker_fee": str(profile.taker_fee),
        "default_slippage": str(profile.default_slippage),
        "slippages": dict(profile.slippages),
        "quantity_rules": dict(profile.quantity_rules),
    }


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time(), tzinfo=UTC)
