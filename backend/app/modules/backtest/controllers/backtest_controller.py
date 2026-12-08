"""Backtests for the admin: launch, list with progress, report, stop and delete. Only the admin, for now."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, LaunchServiceDep, ReportServiceDep, require_role
from app.core.models.enums import RoleType
from app.modules.backtest.controllers.models.requests import BacktestRequest, RerunRequest
from app.modules.backtest.controllers.models.responses import ReportResponse, RunIdResponse, RunResponse, StrategySpecResponse

MAX_RUNS = 100

router = APIRouter(prefix="/backtest", tags=["backtest"], dependencies=[require_role(RoleType.ADMIN)])


@router.get("/runs")
async def runs(reports: ReportServiceDep, limit: Annotated[int, Query(ge=1, le=MAX_RUNS)] = 50) -> list[RunResponse]:
    """The latest backtests, newest first, with the progress of the running one."""
    return await reports.runs(limit)


@router.post("/runs", status_code=201)
async def launch(body: BacktestRequest, launcher: LaunchServiceDep, reports: ReportServiceDep, user: CurrentUser) -> ReportResponse:
    """Saves the run with its snapshot and queues it; the jobs process runs backtests one at a time."""
    run_id = await launcher.launch(body, user.id)
    return await reports.report(run_id)


@router.get("/runs/{run_id}")
async def report(run_id: int, reports: ReportServiceDep) -> ReportResponse:
    """The report, recomputed from the saved trades and equity every time."""
    return await reports.report(run_id)


@router.post("/runs/{run_id}/rerun", status_code=201)
async def rerun(run_id: int, body: RerunRequest, launcher: LaunchServiceDep, user: CurrentUser) -> RunIdResponse:
    """Launches a run again with the same settings and cost copy, on today's code; returns the id of the new run."""
    return RunIdResponse(id=await launcher.rerun(run_id, body.name, user.id))


@router.post("/runs/{run_id}/stop")
async def stop(run_id: int, launcher: LaunchServiceDep, reports: ReportServiceDep) -> ReportResponse:
    """Stops a waiting run at once, a running one at the end of the day it is reading; nothing partial is saved."""
    await launcher.stop(run_id)
    return await reports.report(run_id)


@router.delete("/runs/{run_id}", status_code=204)
async def delete(run_id: int, launcher: LaunchServiceDep) -> None:
    """Deletes a finished, failed or stopped run with all its trades, events and equity."""
    await launcher.delete(run_id)


@router.get("/strategies")
async def strategies(reports: ReportServiceDep) -> list[StrategySpecResponse]:
    """The strategies the engine knows, with their parameters and defaults."""
    return reports.strategies()
