"""Queries of the `funding_rates` table."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.core.models.value_models import Period, Symbol
from app.db.repository import Repository
from app.engine.models.market import Funding
from app.modules.market.repositories.models.tables import FundingRate


class FundingRepository(Repository[FundingRate]):
    model = FundingRate

    async def upsert(self, market_id: int, funding: list[Funding]) -> None:
        """Stores the rates; a rate already stored for the same time is overwritten."""
        if not funding:
            return
        stmt = insert(FundingRate)
        stmt = stmt.on_conflict_do_update(index_elements=["market_id", "funding_time"], set_={"rate": stmt.excluded.rate})
        await self._session.execute(stmt, [{"market_id": market_id, "funding_time": rate.time, "rate": rate.rate} for rate in funding])

    async def read(self, market_id: int, symbol: Symbol, period: Period) -> list[Funding]:
        """Rates of the period in time order."""
        rows = await self._session.scalars(
            select(FundingRate)
            .where(FundingRate.market_id == market_id, FundingRate.funding_time >= period.start, FundingRate.funding_time < period.end)
            .order_by(FundingRate.funding_time)
        )
        return [Funding(symbol, row.funding_time, row.rate) for row in rows]
