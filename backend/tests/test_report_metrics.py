from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.engine.models.enums import PositionStatus
from app.modules.backtest.services.helpers.report_metrics import buy_and_hold, drawdown_of, equity_line, metrics
from app.modules.backtest.services.models.report_models import EquityValue
from app.modules.engine_runs.repositories.models.tables import EnginePosition

T0 = datetime(2025, 1, 1, tzinfo=UTC)


def _line(*values: int) -> list[EquityValue]:
    return [EquityValue(T0 + timedelta(hours=i), Decimal(value)) for i, value in enumerate(values)]


def _position(net: str, status: PositionStatus = PositionStatus.CLOSED) -> EnginePosition:
    return EnginePosition(net_pnl=Decimal(net), status=status, fees=Decimal(1), funding=Decimal("0.5"), slippage=Decimal(2))


def test_metrics_of_wins_and_losses() -> None:
    positions = [_position("300"), _position("100"), _position("-200", PositionStatus.LIQUIDATED)]
    result = metrics(Decimal(1000), positions, _line(1000, 1300, 1100, 1200))
    assert (result.final_equity, result.net_pnl, result.total_return) == (Decimal(1200), Decimal(200), Decimal("0.2"))
    assert (result.trades, result.winning_trades, result.liquidations) == (3, 2, 1)
    assert (result.average_win, result.average_loss, result.profit_factor) == (Decimal(200), Decimal(-200), Decimal(2))
    assert (result.costs.fees, result.costs.funding, result.costs.slippage) == (Decimal(3), Decimal("1.5"), Decimal(6))


def test_no_losing_trade_has_no_profit_factor() -> None:
    result = metrics(Decimal(1000), [_position("10")], _line(1000, 1010))
    assert (result.profit_factor, result.win_rate) == (None, Decimal(1))


def test_drawdown_and_longest_recovery() -> None:
    drawdown = drawdown_of(_line(100, 80, 90, 100, 120, 110))
    assert drawdown.max_drawdown == Decimal("0.2")
    assert drawdown.longest_recovery_hours == 3  # under 100 from hour 0 to hour 3


def test_still_under_the_peak_at_the_end_counts() -> None:
    assert drawdown_of(_line(100, 120, 90, 95, 100)).longest_recovery_hours == 3
    assert drawdown_of(_line(100, 110)).longest_recovery_hours is None


def test_buy_and_hold_splits_the_capital_equally() -> None:
    times = [T0, T0 + timedelta(hours=1)]
    sol = {T0: Decimal(100), times[1]: Decimal(150)}
    btc = {T0: Decimal(1000), times[1]: Decimal(1000)}
    assert buy_and_hold(Decimal(1000), [sol, btc], times) == {T0: Decimal(1000), times[1]: Decimal(1250)}


def test_equity_line_has_drawdown_and_buy_hold() -> None:
    line = equity_line(_line(100, 50), {T0: Decimal(100)})
    assert [(point.drawdown, point.buy_hold) for point in line] == [(Decimal(0), Decimal(100)), (Decimal("0.5"), None)]
