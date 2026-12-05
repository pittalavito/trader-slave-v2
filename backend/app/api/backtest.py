"""Backtests for the admin: launch, list with progress, report, stop and delete. Only the admin, for now."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import BacktestLauncherDep, BacktestReportsDep, CurrentUser, require_role
from app.core.security import Role
from app.modules.backtest.schemas import BacktestIn, CostProfileOut, ReportOut, RunOut

MAX_RUNS = 100

router = APIRouter(prefix="/backtest", tags=["backtest"], dependencies=[require_role(Role.ADMIN)])


@router.get("/runs")
async def runs(reports: BacktestReportsDep, limit: Annotated[int, Query(ge=1, le=MAX_RUNS)] = 50) -> list[RunOut]:
    """The latest backtests, newest first, with the progress of the running one."""
    return await reports.runs(limit)


@router.post("/runs", status_code=201)
async def launch(body: BacktestIn, launcher: BacktestLauncherDep, reports: BacktestReportsDep, user: CurrentUser) -> ReportOut:
    """Saves the run with its snapshot and queues it; the jobs process runs backtests one at a time."""
    run_id = await launcher.launch(body, user.id)
    return await reports.report(run_id)


@router.get("/runs/{run_id}")
async def report(run_id: int, reports: BacktestReportsDep) -> ReportOut:
    """The report, recomputed from the saved trades and equity every time."""
    return await reports.report(run_id)


@router.post("/runs/{run_id}/stop")
async def stop(run_id: int, launcher: BacktestLauncherDep, reports: BacktestReportsDep) -> ReportOut:
    """Stops a waiting run at once, a running one at the end of the day it is reading; nothing partial is saved."""
    await launcher.stop(run_id)
    return await reports.report(run_id)


@router.delete("/runs/{run_id}", status_code=204)
async def delete(run_id: int, launcher: BacktestLauncherDep) -> None:
    """Deletes a finished, failed or stopped run with all its trades, events and equity."""
    await launcher.delete(run_id)


@router.get("/cost-profiles")
async def cost_profiles(reports: BacktestReportsDep) -> list[CostProfileOut]:
    return await reports.cost_profiles()


@router.get("/strategies")
async def strategies(reports: BacktestReportsDep) -> list[str]:
    """The strategies the engine knows, by name."""
    return reports.strategy_names()
