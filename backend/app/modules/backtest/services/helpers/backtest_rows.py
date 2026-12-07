"""Rows of the run tables from a backtest result: closed positions, events, equity snapshots."""

from decimal import Decimal

from app.engine.execution.simulated.models.book_models import ClosedTrade, EquityPoint
from app.engine.models.enums import CloseReasonType, DirectionType, PositionStatus
from app.engine.modes.backtest.models.backtest_models import BacktestResult, LoggedEvent
from app.modules.engine_runs.repositories.models.columns import RunDataNotes
from app.modules.engine_runs.repositories.models.tables import EngineEquitySnapshot, EngineEvent, EnginePosition

MAX_REASON_LENGTH = 500


def position_row(run_id: int, trade: ClosedTrade) -> EnginePosition:
    position = trade.position
    is_liquidated = trade.close_reason.value == CloseReasonType.LIQUIDATION.value
    return EnginePosition(
        run_id=run_id,
        run_strategy_id=position.run_strategy_id,
        market_id=position.market_id,
        direction=DirectionType(position.direction.value),
        status=PositionStatus.LIQUIDATED if is_liquidated else PositionStatus.CLOSED,
        quantity=position.quantity,
        entry_price=position.entry_price,
        exit_price=trade.exit_price,
        leverage=position.leverage,
        margin=position.margin,
        liquidation_price=position.liquidation_price,
        stop_price=position.stop_price,
        highest_price=position.highest_price,
        lowest_price=position.lowest_price,
        entry_reason=position.entry_reason[:MAX_REASON_LENGTH],
        close_reason=CloseReasonType(trade.close_reason.value),
        opened_at=position.opened_at,
        closed_at=trade.closed_at,
        fees=position.fees,
        funding=position.funding,
        slippage=position.slippage,
        net_pnl=trade.net_pnl,
        max_unrealized_gain=_best_move(trade),
        max_unrealized_loss=-_worst_move(trade),
    )


def event_row(run_id: int, logged: LoggedEvent, position_ids: dict[int, int]) -> EngineEvent:
    """`position_ids` maps the ids of the simulated book to the saved positions."""
    event = logged.event
    return EngineEvent(
        run_id=run_id,
        run_strategy_id=logged.run_strategy_id,
        market_id=event.market_id,
        position_id=position_ids.get(event.position_id) if event.position_id is not None else None,
        time=logged.time,
        event_type=event.event_type,
        reason=event.reason[:MAX_REASON_LENGTH],
        details=event.details,
    )


def equity_row(run_id: int, point: EquityPoint) -> EngineEquitySnapshot:
    return EngineEquitySnapshot(
        run_id=run_id,
        run_strategy_id=point.run_strategy_id,
        time=point.time,
        equity=point.equity,
        cash=point.cash,
        unrealized_pnl=point.unrealized_pnl,
        open_positions=point.open_positions,
    )


def data_notes(result: BacktestResult) -> RunDataNotes:
    return RunDataNotes(
        missing_minutes={str(market_id): count for market_id, count in result.missing_minutes.items()},
        first_cycles={str(strategy_id): time.isoformat() if time else None for strategy_id, time in result.first_cycles.items()},
    )


def _best_move(trade: ClosedTrade) -> Decimal:
    position = trade.position
    move = (
        position.highest_price - position.entry_price
        if position.direction == DirectionType.LONG
        else position.entry_price - position.lowest_price
    )
    return max(move, Decimal(0)) * position.quantity


def _worst_move(trade: ClosedTrade) -> Decimal:
    position = trade.position
    move = (
        position.entry_price - position.lowest_price
        if position.direction == DirectionType.LONG
        else position.highest_price - position.entry_price
    )
    return max(move, Decimal(0)) * position.quantity
