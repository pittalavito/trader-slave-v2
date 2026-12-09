"""The simulated book: the execution and portfolio layers of backtests and simulation.

The cycle sends orders at the close of a candle; the book fills them on the following 1-minute
candles. For every minute and market, in this order (worst case first):
1. market orders fill at the open, with slippage and the taker fee;
2. liquidations by gap, then stops (exit at the stop or at the open if it gapped beyond it);
3. limit orders fill all or nothing if the minute goes beyond the limit, maker fee;
4. expired limit orders are cancelled or switched to market orders (filled at the next open);
5. highest and lowest price of each open position are updated.
At every midnight UTC the book keeps the equity of each strategy: the daily brakes compare with it.
"""

from datetime import datetime, timedelta
from decimal import Decimal

from app.engine.execution.simulated.ledger import Ledger
from app.engine.execution.simulated.models.book_models import ClosedTrade, EquityPoint, Fill, MarketSetup, SimOrder, SimPosition
from app.engine.execution.simulated.prices import is_gap_liquidation, is_limit_filled, stop_exit_price, with_slippage
from app.engine.interfaces import EventLog, ExecutionLayer, PortfolioLayer
from app.engine.models.decisions import Exit, LastClose, MarketOrder, OpenPosition, SizedEntry, StopMove, StrategyState
from app.engine.models.enums import CloseReasonType, DirectionType, EventType, ExpiryType, OrderPurposeType
from app.engine.models.events import EngineEventRecord
from app.engine.models.market import Candle
from app.engine.risk.interfaces import PortfolioDay

MINUTE = timedelta(minutes=1)


class SimulatedBook(ExecutionLayer, PortfolioLayer, PortfolioDay):
    def __init__(self, markets: dict[int, MarketSetup], capitals: dict[int, Decimal], events: EventLog, start: datetime) -> None:
        self._ledger = Ledger(markets, capitals, events)
        self._events = events
        self._orders: list[SimOrder] = []
        self._now = start  # close time of the last processed minute: orders sent now fill from the next minute
        self._next_order_id = 1
        self._day_start = dict(capitals)  # equity of each strategy at the last midnight UTC

    # Portfolio layer

    async def state(self, run_strategy_id: int) -> StrategyState:
        positions = tuple(position.view() for position in self._ledger.positions_of(run_strategy_id))
        waiting = tuple(o.market_id for o in self._orders if o.run_strategy_id == run_strategy_id and o.purpose == OrderPurposeType.ENTRY)
        equity = self._ledger.equity(run_strategy_id)
        return StrategyState(run_strategy_id, equity, positions, waiting, self._last_closes(run_strategy_id))

    def _last_closes(self, run_strategy_id: int) -> tuple[LastClose, ...]:
        newest = self._ledger.accounts[run_strategy_id].last_by_market
        return tuple(
            LastClose(market_id, trade.position.direction, trade.close_reason, trade.closed_at) for market_id, trade in newest.items()
        )

    def closed_trades(self, run_strategy_id: int) -> list[ClosedTrade]:
        return list(self._ledger.accounts[run_strategy_id].closed)

    def cash(self, run_strategy_id: int) -> Decimal:
        return self._ledger.accounts[run_strategy_id].cash

    def equity_point(self, run_strategy_id: int | None) -> EquityPoint:
        """Equity now, for the equity curve: one strategy, or all of them with None."""
        strategy_ids = list(self._ledger.accounts) if run_strategy_id is None else [run_strategy_id]
        positions = [p for sid in strategy_ids for p in self._ledger.positions_of(sid)]
        cash = sum((self._ledger.accounts[sid].cash for sid in strategy_ids), Decimal(0))
        equity = sum((self._ledger.equity(sid) for sid in strategy_ids), Decimal(0))
        unrealized = equity - cash - sum((position.margin for position in positions), Decimal(0))
        return EquityPoint(run_strategy_id, self._now, equity, cash, unrealized, len(positions))

    # What the brakes read

    async def now(self) -> datetime:
        return self._now

    async def day_start_equity(self, run_strategy_id: int | None) -> Decimal:
        if run_strategy_id is not None:
            return self._day_start[run_strategy_id]
        return sum(self._day_start.values(), Decimal(0))

    async def current_equity(self, run_strategy_id: int | None) -> Decimal:
        strategy_ids = list(self._ledger.accounts) if run_strategy_id is None else [run_strategy_id]
        return sum((self._ledger.equity(strategy_id) for strategy_id in strategy_ids), Decimal(0))

    async def used_slots(self) -> int:
        waiting_entries = sum(1 for order in self._orders if order.purpose == OrderPurposeType.ENTRY)
        return len(self._ledger.positions) + waiting_entries

    # Execution layer

    async def open(self, run_strategy_id: int, sized: SizedEntry) -> None:
        entry = sized.entry
        order = self._new_order(run_strategy_id, entry.market_id, OrderPurposeType.ENTRY, entry.direction == DirectionType.LONG)
        order.plan, order.reason, order.sized = entry.order, entry.reason, sized
        await self._sent(order)

    async def close(self, position: OpenPosition, exit_order: Exit) -> None:
        held = self._ledger.positions[position.position_id]
        order = self._new_order(held.run_strategy_id, held.market_id, OrderPurposeType.EXIT, held.direction == DirectionType.SHORT)
        order.plan, order.reason, order.position_id = exit_order.order, exit_order.reason, held.position_id
        await self._sent(order)

    async def move_stop(self, position: OpenPosition, move: StopMove) -> None:
        self._ledger.positions[position.position_id].stop_price = move.stop_price

    # Time

    async def on_minute(self, candles: dict[int, Candle]) -> None:
        """Processes the 1-minute candle of each market that just closed."""
        for market_id, candle in candles.items():
            await self._process(market_id, candle)
        if not candles:
            return
        last_close = max(candle.open_time for candle in candles.values()) + MINUTE
        if last_close.date() != self._now.date():
            self._day_start = {strategy_id: self._ledger.equity(strategy_id) for strategy_id in self._ledger.accounts}
        self._now = last_close

    async def on_funding(self, market_id: int, rate: Decimal, time: datetime) -> None:
        await self._ledger.apply_funding(market_id, rate, time)

    async def close_all(self, reason: CloseReasonType = CloseReasonType.END_OF_RUN) -> None:
        """Closes every open position at the last price, as a market order (end of a backtest)."""
        for position in list(self._ledger.positions.values()):
            market = self._ledger.markets[position.market_id]
            last_price = self._ledger.last_prices.get(position.market_id, position.entry_price)
            fill = self._fill(last_price, position.direction == DirectionType.SHORT, market, self._now)
            await self._ledger.close(position, fill, reason)
        self._orders.clear()

    async def _process(self, market_id: int, candle: Candle) -> None:
        market = self._ledger.markets[market_id]
        close_time = candle.open_time + MINUTE
        for order in self._due(market_id, candle, is_limit=False):
            await self._execute(order, self._fill(candle.open, order.is_buy, market, candle.open_time))
        await self._check_stops(market_id, candle)
        for order in self._due(market_id, candle, is_limit=True):
            if order.limit and is_limit_filled(order.limit.price, order.is_buy, candle):
                await self._execute(order, Fill(order.limit.price, market.maker_fee, Decimal(0), close_time))
        await self._expire(market_id, close_time)
        self._ledger.last_prices[market_id] = candle.close
        for position in self._ledger.on_market(market_id):
            position.highest_price = max(position.highest_price, candle.high)
            position.lowest_price = min(position.lowest_price, candle.low)

    async def _check_stops(self, market_id: int, candle: Candle) -> None:
        market = self._ledger.markets[market_id]
        for position in self._ledger.on_market(market_id):
            if position.liquidation_price is not None and is_gap_liquidation(position.direction, position.liquidation_price, candle):
                self._drop_orders_of(position.position_id)
                await self._ledger.liquidate(position, candle.open_time, market.taker_fee)
                continue
            price = stop_exit_price(position.direction, position.stop_price, candle)
            if price is None:
                continue
            is_ambiguous = self._has_fillable_exit_limit(position, candle)
            self._drop_orders_of(position.position_id)
            details = {"stop_price": str(position.stop_price), "ambiguous_minute": str(is_ambiguous).lower()}
            event = EngineEventRecord(EventType.STOP_HIT, "Stop reached", market_id, position.position_id, details)
            await self._events.record(position.run_strategy_id, candle.open_time + MINUTE, event)
            fill = self._fill(price, position.direction == DirectionType.SHORT, market, candle.open_time + MINUTE)
            await self._ledger.close(position, fill, CloseReasonType.STOP, is_ambiguous=is_ambiguous)

    async def _expire(self, market_id: int, close_time: datetime) -> None:
        for order in [o for o in self._orders if o.market_id == market_id and o.expires_at and o.expires_at <= close_time]:
            if order.limit and order.limit.on_expiry == ExpiryType.SWITCH_TO_MARKET:
                order.plan, order.placed_at = MarketOrder(), close_time
                await self._order_event(order, EventType.ORDER_TO_MARKET, close_time)
                continue
            self._orders.remove(order)
            await self._order_event(order, EventType.ORDER_EXPIRED, close_time)

    async def _execute(self, order: SimOrder, fill: Fill) -> None:
        self._orders.remove(order)
        if order.sized is not None:
            await self._ledger.open(order.run_strategy_id, order.sized, fill)
            return
        position = self._ledger.positions.get(order.position_id or 0)
        if position is not None:
            self._drop_orders_of(position.position_id)
            await self._ledger.close(position, fill, CloseReasonType.SIGNAL)

    def _due(self, market_id: int, candle: Candle, *, is_limit: bool) -> list[SimOrder]:
        """Waiting orders of the market, of one purpose, placed before this minute started."""
        return [
            order
            for order in self._orders
            if order.market_id == market_id and order.placed_at <= candle.open_time and (order.limit is not None) == is_limit
        ]

    def _has_fillable_exit_limit(self, position: SimPosition, candle: Candle) -> bool:
        return any(
            order.position_id == position.position_id and order.limit and is_limit_filled(order.limit.price, order.is_buy, candle)
            for order in self._orders
        )

    def _drop_orders_of(self, position_id: int) -> None:
        self._orders = [order for order in self._orders if order.position_id != position_id]

    def _fill(self, price: Decimal, is_buy: bool, market: MarketSetup, time: datetime) -> Fill:
        """A taker fill: slippage on top of the price."""
        filled = with_slippage(price, is_buy, market.slippage)
        return Fill(filled, market.taker_fee, abs(filled - price), time)

    def _new_order(self, run_strategy_id: int, market_id: int, purpose: OrderPurposeType, is_buy: bool) -> SimOrder:
        order_id, self._next_order_id = self._next_order_id, self._next_order_id + 1
        return SimOrder(order_id, run_strategy_id, market_id, purpose, is_buy, MarketOrder(), self._now, "")

    async def _sent(self, order: SimOrder) -> None:
        self._orders.append(order)
        await self._order_event(order, EventType.ORDER_SENT, self._now)

    async def _order_event(self, order: SimOrder, event_type: EventType, time: datetime) -> None:
        details = {"purpose": order.purpose.value, "order_type": "limit" if order.limit else "market"}
        if order.sized is not None and order.sized.is_reduced:
            details["size_reduced"] = "capital x leverage below the risk per trade"
        event = EngineEventRecord(event_type, order.reason, order.market_id, order.position_id, details)
        await self._events.record(order.run_strategy_id, time, event)
