"""The sizing layer: how much to buy or sell for an entry.

The quantity comes from the stop: the strategy loses its risk per trade if the stop hits. Then:
- the position is never worth more than capital x leverage, less a small headroom for fee, slippage and the price
  moving until the fill (SIZE_HEADROOM, 1%): if it would be, it is reduced (and marked);
- the quantity is rounded down to the market step, so the risk is never above the risk per trade;
- below the market minimum the entry does not start (buying the minimum would risk more);
- on perpetual markets the stop must come before the liquidation price, or the entry does not start.
Fees and slippage are not part of the risk per trade.
"""

from decimal import ROUND_DOWN, Decimal

from app.engine.interfaces import SizingLayer
from app.engine.models.decisions import Blocked, Entry, LimitOrder, SizedEntry, StrategyState
from app.engine.models.enums import DirectionType
from app.engine.models.market import MarketView
from app.engine.risk.limits import check_leverage
from app.engine.risk.margin import is_stop_before_liquidation, liquidation_price
from app.engine.risk.models.risk_models import SIZE_HEADROOM, MarketRules, StrategyLimits


class RiskSizing(SizingLayer):
    def __init__(self, strategies: dict[int, StrategyLimits], markets: dict[int, MarketRules], leverage_cap: Decimal) -> None:
        for limits in strategies.values():
            check_leverage(limits, leverage_cap)
        self._strategies = strategies
        self._markets = markets

    async def size(self, entry: Entry, market: MarketView, state: StrategyState) -> SizedEntry | Blocked:
        rules = self._markets[entry.market_id]
        limits = self._strategies[state.run_strategy_id]
        leverage = limits.leverage if rules.is_perpetual else Decimal(1)
        price = entry.order.price if isinstance(entry.order, LimitOrder) else market.last_price
        loss_per_unit = price - entry.stop_price if entry.direction == DirectionType.LONG else entry.stop_price - price
        if loss_per_unit <= 0:
            return Blocked("Stop on the wrong side of the entry price")
        if rules.is_perpetual and not is_stop_before_liquidation(
            entry.direction, entry.stop_price, liquidation_price(entry.direction, price, leverage)
        ):
            return Blocked("Stop beyond the liquidation price")
        wanted = state.capital * limits.risk_per_trade / loss_per_unit
        largest = state.capital * leverage * (1 - SIZE_HEADROOM) / price
        quantity = _round_down(min(wanted, largest), rules.quantity_step)
        if quantity < rules.min_quantity:
            return Blocked("Quantity below the market minimum")
        return SizedEntry(entry, quantity, leverage, is_reduced=wanted > largest)


def _round_down(quantity: Decimal, step: Decimal) -> Decimal:
    return (quantity / step).to_integral_value(rounding=ROUND_DOWN) * step
