"""The safe path of the market history: imports with a short queue, lock of the checked history, update after it.

A locked market keeps its history as it is: no import or gap filling touches what comes before `locked_until`,
and new data arrives only with an update, from the end of the lock to now.
"""

from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.clock import Clock
from app.core.errors import DomainError, ValidationError
from app.core.models.value_models import MarketRef
from app.core.observability import observed
from app.modules.jobs.repositories.models.tables import Job
from app.modules.jobs.services.job_service import JobService
from app.modules.market.models.enums import AnomalyStatus, ImportCoinType
from app.modules.market.repositories.anomaly_repository import AnomalyRepository
from app.modules.market.repositories.candle_repository import CandleRepository
from app.modules.market.repositories.market_repository import MarketRepository
from app.modules.market.repositories.models.tables import Market
from app.modules.market.services.models.import_run_models import IMPORT_SOURCE, MARKET_IMPORT, MarketImportJob

# One import running and at most one more waiting: a long queue of imports would keep the jobs process busy for hours.
MAX_ACTIVE_IMPORTS = 2


class HistoryService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], jobs: JobService, clock: Clock) -> None:
        self._session_factory = session_factory
        self._jobs = jobs
        self._clock = clock

    @observed(name="market.submit_import", level="info")
    async def submit_import(self, request: MarketImportJob) -> Job:
        """Queues an import of markets that are not locked.

        Raises:
            ValidationError: The start date is in the future (code "since_in_future").
            DomainError: A market is locked (code "market_locked"), or the queue is full or has the same import
                ("job_queue_full", "job_duplicate").
        """
        if request.since > self._clock.now().date():
            raise ValidationError("The start date cannot be in the future", code="since_in_future")
        locked = await self._locked_symbols(request)
        if locked:
            raise DomainError("Locked markets can only be updated", code="market_locked", details={"markets": locked})
        return await self._jobs.submit_limited(MARKET_IMPORT, request, MAX_ACTIVE_IMPORTS)

    @observed(name="market.submit_update", fields=["market_id"], level="info")
    async def submit_update(self, market_id: int) -> Job:
        """Queues the import of one market from the end of its stored (or locked) history to now.

        Raises:
            NotFoundError: No such market.
            DomainError: The market has no candles yet (code "market_empty"), or the queue is full or has the same import.
        """
        async with self._session_factory() as session:
            market = await MarketRepository(session).get_one(market_id)
            last = await CandleRepository(session).last_open_time(market_id)
        if last is None:
            raise DomainError("The market has no candles to update from", code="market_empty", details={"id": market_id})
        since = (market.locked_until or last).date()  # the importer skips whatever is still locked on that day
        request = MarketImportJob(coins=[ImportCoinType(market.base_asset)], market_types=[market.market_type], since=since)
        return await self._jobs.submit_limited(MARKET_IMPORT, request, MAX_ACTIVE_IMPORTS)

    @observed(name="market.lock_history", fields=["market_id"], level="info")
    async def lock(self, market_id: int) -> datetime:
        """Locks the history of a checked market up to its last stored candle (included).

        Returns:
            The end of the locked history (excluded): one minute after the last candle.

        Raises:
            NotFoundError: No such market.
            DomainError: Anomalies still to review ("anomalies_to_review"), no candles ("market_empty"),
                or an import is waiting or running ("import_active").
        """
        if await self._jobs.active(MARKET_IMPORT):
            raise DomainError("Wait for the imports to finish before locking", code="import_active", details={"id": market_id})
        async with self._session_factory.begin() as session:
            market = await MarketRepository(session).get_one(market_id)
            await _check_lockable(session, market)
            last = await CandleRepository(session).last_open_time(market_id)
            if last is None:
                raise DomainError("The market has no candles to lock", code="market_empty", details={"id": market_id})
            market.locked_until = last + timedelta(minutes=1)
            return market.locked_until

    @observed(name="market.unlock_history", fields=["market_id"], level="info")
    async def unlock(self, market_id: int) -> None:
        """Unlocks the history: it can be imported again, and changed candles overwritten.

        Raises:
            NotFoundError: No such market.
        """
        async with self._session_factory.begin() as session:
            market = await MarketRepository(session).get_one(market_id)
            market.locked_until = None

    async def _locked_symbols(self, request: MarketImportJob) -> list[str]:
        """The requested markets that are locked, e.g. ["SOL/USDT perpetual"]."""
        locked: list[str] = []
        async with self._session_factory() as session:
            markets = MarketRepository(session)
            for symbol, market_type in request.markets():
                market_id = await markets.find_id(MarketRef(IMPORT_SOURCE, market_type, symbol))
                if market_id is not None and (await markets.get_one(market_id)).locked_until is not None:
                    locked.append(f"{symbol} {market_type.value}")
        return locked


async def _check_lockable(session: AsyncSession, market: Market) -> None:
    to_review = await AnomalyRepository(session).count(market_id=market.id, status=AnomalyStatus.TO_REVIEW)
    if to_review:
        details = {"id": market.id, "to_review": to_review}
        raise DomainError("Decide every anomaly before locking", code="anomalies_to_review", details=details)
