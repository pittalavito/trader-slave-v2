"""One cycle of one strategy, at the close of a candle of its timeframe.

Order: exits first, then stop moves, then entries; each entry goes through the engine rules,
the brakes (risk) and the sizing before it reaches execution. The same cycle runs backtests,
simulation and real money: only the layers it receives change.

An exception raised by the strategy is not caught here: whoever runs the cycle decides
(live: pause only that strategy; backtest: the run fails).
"""

from dataclasses import dataclass
from datetime import datetime

from app.core.observability import correlation_scope, observed
from app.engine.contract.decisions import CycleInput, Entry, Exit, OpenPosition, StopMove
from app.engine.contract.events import EngineEventRecord, EventKind
from app.engine.contract.layers import (
    Blocked,
    EventLog,
    ExecutionLayer,
    MarketDataLayer,
    PortfolioLayer,
    RiskLayer,
    SizedEntry,
    SizingLayer,
    Strategy,
    StrategyState,
)
from app.engine.contract.models import MarketView, Side


@dataclass(frozen=True, slots=True)
class StrategySetup:
    """Which strategy of which run, and its markets."""

    run_strategy_id: int
    market_ids: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class CycleLayers:
    """The shared layers, the same for every strategy of a run."""

    market_data: MarketDataLayer
    risk: RiskLayer
    sizing: SizingLayer
    execution: ExecutionLayer
    portfolio: PortfolioLayer
    events: EventLog


class StrategyCycle:
    def __init__(self, setup: StrategySetup, strategy: Strategy, layers: CycleLayers) -> None:
        self._setup = setup
        self._strategy = strategy
        self._layers = layers

    @observed(name="engine.run_cycle")
    async def run(self, now: datetime) -> None:
        """Runs one cycle at `now`, the close time of the candle that just closed."""
        strategy_id = self._setup.run_strategy_id
        with correlation_scope(run_strategy_id=strategy_id, strategy=self._strategy.name):
            journal = _Journal(self._layers.events, strategy_id, now)
            state = await self._layers.portfolio.state(strategy_id)
            markets = await self._layers.market_data.views(self._setup.market_ids, self._strategy.needs, now)
            decision = self._strategy.decide(CycleInput(now, markets, state.positions))
            await self._close(decision.exits, state, journal)
            await self._move_stops(decision.stop_moves, state, journal)
            await self._open(decision.entries, markets, journal)

    async def _close(self, exits: tuple[Exit, ...], state: StrategyState, journal: "_Journal") -> None:
        for exit_order in exits:
            position = _find_position(state, exit_order.position_id)
            if position is None:
                await journal.error("Exit for a position the strategy does not hold", position_id=exit_order.position_id)
                continue
            await self._layers.execution.close(position, exit_order)

    async def _move_stops(self, moves: tuple[StopMove, ...], state: StrategyState, journal: "_Journal") -> None:
        for move in moves:
            position = _find_position(state, move.position_id)
            if position is None:
                await journal.error("Stop move for a position the strategy does not hold", position_id=move.position_id)
                continue
            if not _lowers_risk(position, move):
                await journal.error("Stop move ignored: it would widen the risk", position_id=position.position_id)
                continue
            await self._layers.execution.move_stop(position, move)
            details = {"old_stop": str(position.stop_price), "new_stop": str(move.stop_price)}
            await journal.record(EngineEventRecord(EventKind.STOP_MOVED, move.reason, position.market_id, position.position_id, details))

    async def _open(self, entries: tuple[Entry, ...], markets: tuple[MarketView, ...], journal: "_Journal") -> None:
        for entry in entries:
            market = next((view for view in markets if view.market_id == entry.market_id), None)
            if market is None:
                await journal.error("Entry on a market the strategy does not trade", market_id=entry.market_id)
                continue
            # State read again before every entry: exits and earlier entries of this cycle count.
            state = await self._layers.portfolio.state(self._setup.run_strategy_id)
            await self._try_entry(entry, market, state, journal)

    async def _try_entry(self, entry: Entry, market: MarketView, state: StrategyState, journal: "_Journal") -> None:
        details = {"side": entry.side.value, "stop_price": str(entry.stop_price), "price": str(market.last_price)}
        await journal.record(EngineEventRecord(EventKind.SIGNAL, entry.reason, entry.market_id, details=details))
        blocked = _engine_rules(entry, market, state) or await self._layers.risk.check_entry(entry, state)
        if blocked is None:
            sized = await self._layers.sizing.size(entry, market, state)
            if isinstance(sized, SizedEntry):
                await self._layers.execution.open(self._setup.run_strategy_id, sized)
                return
            blocked = sized
        await journal.record(EngineEventRecord(EventKind.ENTRY_BLOCKED, blocked.reason, entry.market_id))


class _Journal:
    """Writes events of one strategy at the cycle time."""

    def __init__(self, events: EventLog, run_strategy_id: int, now: datetime) -> None:
        self._events = events
        self._run_strategy_id = run_strategy_id
        self._now = now

    async def record(self, event: EngineEventRecord) -> None:
        await self._events.record(self._run_strategy_id, self._now, event)

    async def error(self, reason: str, *, market_id: int | None = None, position_id: int | None = None) -> None:
        await self.record(EngineEventRecord(EventKind.ERROR, reason, market_id, position_id))


def _find_position(state: StrategyState, position_id: int) -> OpenPosition | None:
    return next((position for position in state.positions if position.position_id == position_id), None)


def _lowers_risk(position: OpenPosition, move: StopMove) -> bool:
    """A long stop may only go up, a short stop may only go down."""
    if position.side == Side.LONG:
        return move.stop_price > position.stop_price
    return move.stop_price < position.stop_price


def _engine_rules(entry: Entry, market: MarketView, state: StrategyState) -> Blocked | None:
    """Rules no layer can change: one position per market (an entry order still waiting counts), stop on the losing side."""
    if any(position.market_id == entry.market_id for position in state.positions):
        return Blocked("A position is already open on this market")
    if entry.market_id in state.waiting_entry_markets:
        return Blocked("An entry order is already waiting on this market")
    is_stop_on_losing_side = entry.stop_price < market.last_price if entry.side == Side.LONG else entry.stop_price > market.last_price
    if not is_stop_on_losing_side:
        return Blocked("Stop on the wrong side of the price")
    return None
