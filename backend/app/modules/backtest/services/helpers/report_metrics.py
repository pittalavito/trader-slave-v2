"""Numbers of a backtest report, computed from the saved positions and equity every time the report opens.

Decided (engine part 6): nothing is stored, so old runs always show every metric of the current code.
Buy and hold: the starting capital split equally among the coins of the run, bought at the start and held.
"""

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from app.engine.models.enums import PositionStatus
from app.modules.backtest.controllers.models.responses import CostsResponse, EquityPointResponse, MetricsResponse
from app.modules.backtest.services.models.report_models import Closes, Drawdown, EquityValue
from app.modules.engine_runs.repositories.models.tables import EnginePosition

ZERO = Decimal(0)


def metrics(starting_capital: Decimal, positions: Sequence[EnginePosition], equity: Sequence[EquityValue]) -> MetricsResponse:
    """The report numbers of a whole run or of one strategy (its own capital and positions)."""
    closed = [position for position in positions if position.net_pnl is not None]
    pnls = [position.net_pnl for position in closed if position.net_pnl is not None]
    wins = [pnl for pnl in pnls if pnl > 0]
    losses = [pnl for pnl in pnls if pnl <= 0]
    final_equity = equity[-1].equity if equity else starting_capital + sum(pnls, ZERO)
    drawdown = drawdown_of(equity)
    return MetricsResponse(
        final_equity=final_equity,
        net_pnl=final_equity - starting_capital,
        total_return=(final_equity - starting_capital) / starting_capital,
        buy_hold_return=None,
        trades=len(pnls),
        winning_trades=len(wins),
        win_rate=_ratio(Decimal(len(wins)), Decimal(len(pnls))),
        average_win=_average(wins),
        average_loss=_average(losses),
        profit_factor=_ratio(sum(wins, ZERO), -sum(losses, ZERO)),
        max_drawdown=drawdown.max_drawdown,
        longest_recovery_hours=drawdown.longest_recovery_hours,
        liquidations=sum(1 for position in closed if position.status is PositionStatus.LIQUIDATED),
        costs=costs_of(closed),
    )


def costs_of(positions: Sequence[EnginePosition]) -> CostsResponse:
    return CostsResponse(
        fees=sum((position.fees for position in positions), ZERO),
        funding=sum((position.funding for position in positions), ZERO),
        slippage=sum((position.slippage for position in positions), ZERO),
    )


def drawdown_of(equity: Sequence[EquityValue]) -> Drawdown:
    """Largest fall from a peak, and the longest time spent under a previous peak (still under at the end counts)."""
    if not equity:
        return Drawdown(ZERO, None)
    peak = equity[0]
    max_drawdown, longest, is_under = ZERO, None, False
    for point in equity[1:]:
        if point.equity >= peak.equity:
            if is_under:
                longest = max(longest or 0, _hours(peak.time, point.time))
            peak, is_under = point, False
            continue
        is_under = True
        max_drawdown = max(max_drawdown, (peak.equity - point.equity) / peak.equity)
    if is_under:
        longest = max(longest or 0, _hours(peak.time, equity[-1].time))
    return Drawdown(max_drawdown, longest)


def equity_line(equity: Sequence[EquityValue], buy_hold: dict[datetime, Decimal]) -> list[EquityPointResponse]:
    """The equity points with the buy-and-hold value at the same time and the drawdown from the peak so far."""
    points: list[EquityPointResponse] = []
    peak = ZERO
    for point in equity:
        peak = max(peak, point.equity)
        drawdown = (peak - point.equity) / peak if peak > 0 else ZERO
        points.append(EquityPointResponse(time=point.time, equity=point.equity, buy_hold=buy_hold.get(point.time), drawdown=drawdown))
    return points


def buy_and_hold(capital: Decimal, closes_by_market: Sequence[Closes], times: Sequence[datetime]) -> Closes:
    """Value at each time of the capital split equally among the markets, bought at the first close of each.

    A time is left out when a market has no close at or before it.
    """
    if not closes_by_market:
        return {}
    share = capital / len(closes_by_market)
    values: dict[datetime, Decimal] = {}
    lines = [_HeldLine(closes) for closes in closes_by_market]
    for time in times:
        prices = [line.ratio_at(time) for line in lines]
        if all(price is not None for price in prices):
            values[time] = sum((share * price for price in prices if price is not None), ZERO)
    return values


class _HeldLine:
    """Price of one market relative to its first close, read forward in time (times must come in order)."""

    def __init__(self, closes: dict[datetime, Decimal]) -> None:
        self._times = sorted(closes)
        self._closes = closes
        self._index = -1

    def ratio_at(self, time: datetime) -> Decimal | None:
        while self._index + 1 < len(self._times) and self._times[self._index + 1] <= time:
            self._index += 1
        if self._index < 0:
            return None
        first = self._closes[self._times[0]]
        return self._closes[self._times[self._index]] / first


def _hours(start: datetime, end: datetime) -> int:
    return int((end - start).total_seconds() // 3600)


def _ratio(numerator: Decimal, denominator: Decimal) -> Decimal | None:
    return None if denominator == 0 else numerator / denominator


def _average(values: list[Decimal]) -> Decimal | None:
    return None if not values else sum(values, ZERO) / len(values)
