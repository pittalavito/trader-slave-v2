"""Accounts and positions of the simulated book: opening, closing, liquidation, funding, equity.

Isolated margin: opening moves margin and fee out of the strategy cash; closing gives back the margin
plus the price result minus the fee; a liquidation keeps the margin. Funding moves cash while open.
"""

from datetime import datetime
from decimal import Decimal

from app.engine.execution.simulated.models.book_models import ClosedTrade, Fill, MarketSetup, SimPosition, StrategyAccount
from app.engine.execution.simulated.prices import funding_payment, price_pnl
from app.engine.interfaces import EventLog
from app.engine.models.decisions import SizedEntry
from app.engine.models.enums import CloseReasonType, DirectionType, EventType
from app.engine.models.events import EngineEventRecord
from app.engine.risk.margin import liquidation_price


class Ledger:
    def __init__(self, markets: dict[int, MarketSetup], capitals: dict[int, Decimal], events: EventLog) -> None:
        self.markets = markets
        self.accounts = {strategy_id: StrategyAccount(cash=capital) for strategy_id, capital in capitals.items()}
        self.positions: dict[int, SimPosition] = {}
        self.last_prices: dict[int, Decimal] = {}
        self._events = events
        self._next_id = 1

    def positions_of(self, run_strategy_id: int, market_id: int | None = None) -> list[SimPosition]:
        return [
            position
            for position in self.positions.values()
            if position.run_strategy_id == run_strategy_id and market_id in (None, position.market_id)
        ]

    def on_market(self, market_id: int) -> list[SimPosition]:
        return [position for position in self.positions.values() if position.market_id == market_id]

    def equity(self, run_strategy_id: int) -> Decimal:
        """Free cash plus margin and price result of the open positions at the last known prices."""
        open_value = sum(
            (position.margin + self._unrealized(position) for position in self.positions_of(run_strategy_id)),
            Decimal(0),
        )
        return self.accounts[run_strategy_id].cash + open_value

    async def open(self, run_strategy_id: int, sized: SizedEntry, fill: Fill) -> None:
        entry = sized.entry
        market = self.markets[entry.market_id]
        if entry.direction == DirectionType.SHORT and not market.is_perpetual:
            await self._error(run_strategy_id, fill.time, "Short entries need a perpetual market", entry.market_id)
            return
        leverage = sized.leverage if market.is_perpetual else Decimal(1)
        notional = sized.quantity * fill.price
        margin, fee = notional / leverage, notional * fill.fee_rate
        account = self.accounts[run_strategy_id]
        if margin + fee > account.cash:
            await self._blocked(run_strategy_id, fill.time, "Not enough free capital for the entry", entry.market_id)
            return
        account.cash -= margin + fee
        position = self._new_position(run_strategy_id, sized, fill, margin)
        position.fees, position.slippage = fee, fill.slippage_per_unit * sized.quantity
        self.positions[position.position_id] = position
        details = {"price": str(fill.price), "quantity": str(sized.quantity), "leverage": str(leverage), "fee": str(fee)}
        await self._record(position, fill.time, EngineEventRecord(EventType.ORDER_FILLED, entry.reason, details=details))

    async def close(self, position: SimPosition, fill: Fill, reason: CloseReasonType, *, is_ambiguous: bool = False) -> None:
        fee = position.quantity * fill.price * fill.fee_rate
        gross = price_pnl(position.direction, position.quantity, position.entry_price, fill.price)
        self.accounts[position.run_strategy_id].cash += position.margin + gross - fee
        position.fees += fee
        position.slippage += fill.slippage_per_unit * position.quantity
        await self._finish(
            position, ClosedTrade(position, fill.price, fill.time, reason, gross - position.fees - position.funding, is_ambiguous)
        )

    async def liquidate(self, position: SimPosition, time: datetime, taker_fee: Decimal) -> None:
        """The margin is lost; the fee on the liquidated value is paid on top."""
        price = position.liquidation_price or position.entry_price
        fee = position.quantity * price * taker_fee
        self.accounts[position.run_strategy_id].cash -= fee
        position.fees += fee
        await self._record(position, time, EngineEventRecord(EventType.LIQUIDATION, "Price beyond the liquidation price"))
        await self._finish(
            position, ClosedTrade(position, price, time, CloseReasonType.LIQUIDATION, -position.margin - position.fees - position.funding)
        )

    async def apply_funding(self, market_id: int, rate: Decimal, time: datetime) -> None:
        if not self.markets[market_id].is_perpetual:
            return
        for position in self.on_market(market_id):
            notional = position.quantity * self.last_prices.get(market_id, position.entry_price)
            payment = funding_payment(position.direction, notional, rate)
            position.funding += payment
            self.accounts[position.run_strategy_id].cash -= payment

    def _new_position(self, run_strategy_id: int, sized: SizedEntry, fill: Fill, margin: Decimal) -> SimPosition:
        entry = sized.entry
        is_perpetual = self.markets[entry.market_id].is_perpetual
        leverage = sized.leverage if is_perpetual else Decimal(1)
        position_id, self._next_id = self._next_id, self._next_id + 1
        return SimPosition(
            position_id=position_id,
            run_strategy_id=run_strategy_id,
            market_id=entry.market_id,
            direction=entry.direction,
            quantity=sized.quantity,
            entry_price=fill.price,
            leverage=leverage,
            margin=margin,
            liquidation_price=liquidation_price(entry.direction, fill.price, leverage) if is_perpetual else None,
            stop_price=entry.stop_price,
            entry_reason=entry.reason,
            opened_at=fill.time,
            highest_price=fill.price,
            lowest_price=fill.price,
        )

    def _unrealized(self, position: SimPosition) -> Decimal:
        price = self.last_prices.get(position.market_id, position.entry_price)
        return price_pnl(position.direction, position.quantity, position.entry_price, price)

    async def _finish(self, position: SimPosition, trade: ClosedTrade) -> None:
        del self.positions[position.position_id]
        account = self.accounts[position.run_strategy_id]
        account.closed.append(trade)
        account.last_by_market[position.market_id] = trade
        details = {"exit_price": str(trade.exit_price), "net_pnl": str(trade.net_pnl)}
        event = EngineEventRecord(EventType.POSITION_CLOSED, trade.close_reason.value, details=details)
        await self._record(position, trade.closed_at, event)

    async def _record(self, position: SimPosition, time: datetime, event: EngineEventRecord) -> None:
        located = EngineEventRecord(event.event_type, event.reason, position.market_id, position.position_id, event.details)
        await self._events.record(position.run_strategy_id, time, located)

    async def _blocked(self, run_strategy_id: int, time: datetime, reason: str, market_id: int) -> None:
        """An entry that could not start for a known reason, e.g. the fill price left no room for margin and fee."""
        await self._events.record(run_strategy_id, time, EngineEventRecord(EventType.ENTRY_BLOCKED, reason, market_id))

    async def _error(self, run_strategy_id: int, time: datetime, reason: str, market_id: int) -> None:
        await self._events.record(run_strategy_id, time, EngineEventRecord(EventType.ERROR, reason, market_id))
