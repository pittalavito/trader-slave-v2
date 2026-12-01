"""Market data for the admin page: summary of what is stored, and imports from Binance run as jobs."""

from fastapi import APIRouter

from app.api.deps import ContainerDep, JobsDep, MarketReaderDep, require_role
from app.core.errors import ValidationError
from app.core.security import Role
from app.modules.market.schemas import ImportJobOut, MarketImportRequest, MarketSummaryOut
from app.modules.market.services.import_run_service import MARKET_IMPORT

RECENT_IMPORTS = 10  # how many past imports the page lists

router = APIRouter(prefix="/market", tags=["market"], dependencies=[require_role(Role.ADMIN)])


@router.get("/summary")
async def summary(reader: MarketReaderDep) -> list[MarketSummaryOut]:
    return [MarketSummaryOut.from_summary(item) for item in await reader.summary()]


@router.get("/imports")
async def recent_imports(jobs: JobsDep) -> list[ImportJobOut]:
    """The latest imports, newest first: waiting, running and finished."""
    return [ImportJobOut.from_job(job) for job in await jobs.latest(MARKET_IMPORT, RECENT_IMPORTS)]


@router.post("/imports", status_code=201)
async def start_import(body: MarketImportRequest, jobs: JobsDep, container: ContainerDep) -> ImportJobOut:
    """Queues an import; it starts when the jobs before it are finished."""
    if body.since > container.clock.now().date():
        raise ValidationError("The start date cannot be in the future", code="since_in_future")
    return ImportJobOut.from_job(await jobs.submit(MARKET_IMPORT, body))


@router.post("/imports/{job_id}/stop")
async def stop_import(job_id: int, jobs: JobsDep) -> ImportJobOut:
    """Stops an import: a waiting one at once, a running one at the end of the month it is importing."""
    return ImportJobOut.from_job(await jobs.request_stop(MARKET_IMPORT, job_id))
