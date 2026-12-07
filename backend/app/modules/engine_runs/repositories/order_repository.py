"""Queries of the `engine_orders` table."""

from sqlalchemy import select

from app.db.repository import Repository
from app.engine.models.enums import OrderStatus
from app.modules.engine_runs.repositories.models.tables import EngineOrder

WAITING_STATUSES = (OrderStatus.PENDING, OrderStatus.PARTIALLY_FILLED)


class OrderRepository(Repository[EngineOrder]):
    model = EngineOrder

    async def waiting(self, run_id: int) -> list[EngineOrder]:
        """Orders of the run still waiting to be filled (pending or partially filled), oldest first."""
        query = select(EngineOrder).where(EngineOrder.run_id == run_id, EngineOrder.status.in_(WAITING_STATUSES)).order_by(EngineOrder.id)
        return list(await self._session.scalars(query))
