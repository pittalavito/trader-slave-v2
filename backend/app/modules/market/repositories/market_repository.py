"""Queries of the `markets` table, plus the per-market summary of what is stored."""

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

from app.core.errors import DomainError, NotFoundError
from app.core.models.enums import MarketType
from app.core.models.value_models import MarketRef
from app.db.repository import Repository
from app.modules.market.repositories.models.query_results import MarketSummary
from app.modules.market.repositories.models.tables import Market

# Period and candle count per market, with the anomalies still to review. Hand-written SQL: a lateral join
# over the candles hypertable reads clearer than its SQLAlchemy translation.
_SUMMARY = text("""
    SELECT m.id, m.source, m.market_type, m.symbol, c.first_time, c.last_time, coalesce(c.candles, 0) AS candles,
           (SELECT count(*) FROM data_anomalies a WHERE a.market_id = m.id AND a.anomaly_type = 'gap'
                AND a.status = 'to_review') AS gaps,
           (SELECT count(*) FROM data_anomalies a WHERE a.market_id = m.id AND a.anomaly_type <> 'gap'
                AND a.status = 'to_review') AS suspicious,
           m.locked_until
    FROM markets m
    LEFT JOIN LATERAL (SELECT min(open_time) AS first_time, max(open_time) AS last_time, count(*) AS candles
                       FROM candles WHERE market_id = m.id) c ON true
    ORDER BY m.source, m.symbol, m.market_type
""")


class MarketRepository(Repository[Market]):
    model = Market

    async def get_or_create(self, market: MarketRef) -> int:
        """Id of the market, created if it does not exist yet."""
        await self._session.execute(
            insert(Market)
            .values(source=market.source, market_type=market.market_type, symbol=str(market.symbol), base_asset=market.symbol.base)
            .on_conflict_do_nothing(constraint="uq_markets_source_type_symbol")
        )
        market_id = await self.find_id(market)
        if market_id is None:  # cannot happen after the insert above, unless the row was deleted in between
            raise DomainError("Market could not be created", code="market_upsert_failed", details={"symbol": str(market.symbol)})
        return market_id

    async def get_id(self, market: MarketRef) -> int:
        """Id of a stored market.

        Raises:
            NotFoundError: The market is not stored.
        """
        market_id = await self.find_id(market)
        if market_id is None:
            details = {"source": market.source, "market_type": market.market_type, "symbol": str(market.symbol)}
            raise NotFoundError("Market not found", details=details)
        return market_id

    async def find_id(self, market: MarketRef) -> int | None:
        return await self._session.scalar(
            select(Market.id).filter_by(source=market.source, market_type=market.market_type, symbol=str(market.symbol))
        )

    async def summaries(self) -> list[MarketSummary]:
        rows = await self._session.execute(_SUMMARY)
        return [MarketSummary(row[0], row[1], MarketType(row[2]), *row[3:]) for row in rows]
