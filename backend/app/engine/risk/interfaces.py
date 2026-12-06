"""What the risk layer reads from outside."""

from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal


class PortfolioDay(ABC):
    """What the brakes read from the portfolio. run_strategy_id None means the whole portfolio."""

    @abstractmethod
    async def now(self) -> datetime: ...

    @abstractmethod
    async def day_start_equity(self, run_strategy_id: int | None) -> Decimal:
        """Equity at the last midnight UTC (or at the start, on the first day)."""

    @abstractmethod
    async def current_equity(self, run_strategy_id: int | None) -> Decimal: ...

    @abstractmethod
    async def used_slots(self) -> int:
        """Open positions plus entry orders still waiting, in the whole portfolio."""
