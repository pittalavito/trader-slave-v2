"""Generic repository: the simple queries of any table, written once.

Each area has its own repository that inherits from `Repository[Model]` and adds only its
specific queries. Simple reads need no SQL:

    anomalies = AnomalyRepository(session)
    await anomalies.get(12)
    await anomalies.find_all(status=AnomalyStatus.TO_REVIEW, order_by=DataAnomaly.start_time, limit=50)

A repository works inside the session (and transaction) it receives: the service decides
where a transaction starts and ends, so several repositories can write in the same one.
"""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import QueryableAttribute

from app.core.errors import NotFoundError
from app.db.base import Base


class Repository[ModelT: Base]:
    """Get, find, count and add rows of one model. Filters are equality on column names."""

    model: type[ModelT]  # set by each subclass, e.g. `model = DataAnomaly`

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, entity_id: int) -> ModelT | None:
        """The row with this primary key, or None."""
        entity: ModelT | None = await self._session.get(self.model, entity_id)
        return entity

    async def get_one(self, entity_id: int) -> ModelT:
        """The row with this primary key.

        Raises:
            NotFoundError: No such row.
        """
        entity = await self.get(entity_id)
        if entity is None:
            raise NotFoundError(f"{self.model.__name__} not found", details={"id": entity_id})
        return entity

    async def find_one(self, **filters: Any) -> ModelT | None:
        """The first row matching all the filters, or None."""
        entity: ModelT | None = await self._session.scalar(select(self.model).filter_by(**filters).limit(1))
        return entity

    async def find_all(self, *, order_by: QueryableAttribute[Any] | None = None, limit: int | None = None, **filters: Any) -> list[ModelT]:
        """The rows matching all the filters, in the given order."""
        query = select(self.model).filter_by(**filters)
        if order_by is not None:
            query = query.order_by(order_by)
        rows: list[ModelT] = list(await self._session.scalars(query.limit(limit)))
        return rows

    async def count(self, **filters: Any) -> int:
        query = select(func.count()).select_from(self.model).filter_by(**filters)
        return await self._session.scalar(query) or 0

    def add(self, entity: ModelT) -> None:
        self._session.add(entity)

    def add_all(self, entities: list[ModelT]) -> None:
        self._session.add_all(entities)
