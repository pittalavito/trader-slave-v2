"""The risk layer: brakes that only block new entries. Open positions keep their stop.

- daily loss of a strategy, and of the whole portfolio: the drop of equity since midnight UTC, open
  positions included. Once triggered, entries stay blocked until the next midnight UTC, even if prices recover;
- open positions of the portfolio: entry orders still waiting count too. Strategies run one after the
  other, so the first to send its entry takes the place; in the same minute, the order they were added in.
"""

from datetime import date
from decimal import Decimal

from app.engine.interfaces import RiskLayer
from app.engine.models.decisions import Blocked, Entry, StrategyState
from app.engine.risk.interfaces import PortfolioDay
from app.engine.risk.models.risk_models import PortfolioLimits, StrategyLimits

PORTFOLIO = None  # key of the whole portfolio in the brake calendar


class Brakes(RiskLayer):
    def __init__(self, day: PortfolioDay, strategies: dict[int, StrategyLimits], portfolio: PortfolioLimits) -> None:
        self._day = day
        self._strategies = strategies
        self._portfolio = portfolio
        self._blocked_on: dict[int | None, date] = {}  # day on which a daily brake was triggered

    async def check_entry(self, entry: Entry, state: StrategyState) -> Blocked | None:
        today = (await self._day.now()).date()
        strategy_id = state.run_strategy_id
        if await self._is_braked(strategy_id, self._strategies[strategy_id].daily_loss_limit, today):
            return Blocked("Daily loss brake of the strategy: no new entries until midnight UTC")
        if await self._is_braked(PORTFOLIO, self._portfolio.daily_loss_limit, today):
            return Blocked("Daily loss brake of the portfolio: no new entries until midnight UTC")
        max_open = self._portfolio.max_open_positions
        if max_open is not None and await self._day.used_slots() >= max_open:
            return Blocked("Open positions limit of the portfolio reached")
        return None

    async def _is_braked(self, key: int | None, limit: Decimal | None, today: date) -> bool:
        if self._blocked_on.get(key) == today:
            return True
        if limit is None:
            return False
        start = await self._day.day_start_equity(key)
        if start <= 0 or (start - await self._day.current_equity(key)) / start < limit:
            return False
        self._blocked_on[key] = today
        return True
