"""Market data for the admin page: summary of what is stored, imports from Binance run as jobs, and the history lock."""

from fastapi import APIRouter

from app.api.deps import HistoryServiceDep, JobServiceDep, ReaderServiceDep, require_role
from app.core.models.enums import RoleType
from app.modules.market.controllers.models.requests import MarketImportRequest
from app.modules.market.controllers.models.responses import ImportJobResponse, MarketLockResponse, MarketSummaryResponse
from app.modules.market.services.models.import_run_models import MARKET_IMPORT

RECENT_IMPORTS = 10  # how many past imports the page lists

router = APIRouter(prefix="/market", tags=["market"], dependencies=[require_role(RoleType.ADMIN)])


@router.get("/summary")
async def summary(reader: ReaderServiceDep) -> list[MarketSummaryResponse]:
    return [MarketSummaryResponse.from_summary(item) for item in await reader.summary()]


@router.get("/imports")
async def recent_imports(jobs: JobServiceDep) -> list[ImportJobResponse]:
    """The latest imports, newest first: waiting, running and finished."""
    return [ImportJobResponse.from_job(job) for job in await jobs.latest(MARKET_IMPORT, RECENT_IMPORTS)]


@router.post("/imports", status_code=201)
async def start_import(body: MarketImportRequest, history: HistoryServiceDep) -> ImportJobResponse:
    """Queues an import of markets not locked; refused if another import is already waiting, or the same one is active."""
    return ImportJobResponse.from_job(await history.submit_import(body))


@router.post("/imports/{job_id}/stop")
async def stop_import(job_id: int, jobs: JobServiceDep) -> ImportJobResponse:
    """Stops an import: a waiting one at once, a running one at the end of the month it is importing."""
    return ImportJobResponse.from_job(await jobs.request_stop(MARKET_IMPORT, job_id))


@router.post("/{market_id}/update", status_code=201)
async def update_market(market_id: int, history: HistoryServiceDep) -> ImportJobResponse:
    """Queues the import of one market from the end of its stored or locked history to now."""
    return ImportJobResponse.from_job(await history.submit_update(market_id))


@router.post("/{market_id}/lock")
async def lock_market(market_id: int, history: HistoryServiceDep) -> MarketLockResponse:
    """Locks the checked history of a market: allowed only without anomalies to review and with no import active."""
    return MarketLockResponse(market_id=market_id, locked_until=await history.lock(market_id))


@router.post("/{market_id}/unlock")
async def unlock_market(market_id: int, history: HistoryServiceDep) -> MarketLockResponse:
    await history.unlock(market_id)
    return MarketLockResponse(market_id=market_id, locked_until=None)
