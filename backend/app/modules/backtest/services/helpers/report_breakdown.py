"""Report tables that explain a strategy: closed trades grouped by why they closed.

Like the other report numbers, computed from the saved positions every time the report opens.
"""

from collections.abc import Sequence
from decimal import Decimal

from app.engine.models.enums import CloseReasonType, DirectionType
from app.modules.backtest.controllers.models.responses import CloseReasonResponse
from app.modules.engine_runs.repositories.models.tables import EnginePosition


def close_reasons(positions: Sequence[EnginePosition]) -> list[CloseReasonResponse]:
    """Closed trades by close reason, most frequent first: count, winners, net result and average price move."""
    groups: dict[CloseReasonType, list[EnginePosition]] = {}
    for position in positions:
        if position.close_reason is not None and position.exit_price is not None:
            groups.setdefault(position.close_reason, []).append(position)
    rows = [_row(reason, group) for reason, group in groups.items()]
    return sorted(rows, key=lambda row: (-row.trades, row.close_reason.value))


def _row(reason: CloseReasonType, group: list[EnginePosition]) -> CloseReasonResponse:
    moves = [_move(position) for position in group]
    return CloseReasonResponse(
        close_reason=reason,
        trades=len(group),
        wins=sum(1 for position in group if (position.net_pnl or 0) > 0),
        net_pnl=sum((position.net_pnl or Decimal(0) for position in group), Decimal(0)),
        average_move=sum(moves, Decimal(0)) / len(moves),
    )


def _move(position: EnginePosition) -> Decimal:
    """How far the price went the trade's way, e.g. long from 100 to 103 -> 0.03; short from 100 to 103 -> -0.03."""
    exit_price = position.exit_price or position.entry_price
    move = (exit_price - position.entry_price) / position.entry_price
    return move if position.direction is DirectionType.LONG else -move
