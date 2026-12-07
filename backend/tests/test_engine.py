from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

from app.core.models.enums import Timeframe
from app.core.models.value_models import Symbol
from app.engine.cycle import StrategyCycle
from app.engine.interfaces import EventLog, ExecutionLayer, MarketDataLayer, PortfolioLayer, RiskLayer, SizingLayer, Strategy
from app.engine.models.cycle_models import CycleLayers, StrategySetup
from app.engine.models.decisions import Blocked, CycleInput, Decision, Entry, Exit, OpenPosition, SizedEntry, StopMove, StrategyState
from app.engine.models.enums import DirectionType, EventType
from app.engine.models.events import EngineEventRecord
from app.engine.models.market import Candle, CandleNeed, MarketView

NOW = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
SOL, BTC = 1, 2
PRICE = Decimal("100")


class FixedStrategy(Strategy):
    name = "fixed"
    needs = (CandleNeed(Timeframe.M5, 2),)

    def __init__(self, decision: Decision) -> None:
        self.decision = decision
        self.seen: list[CycleInput] = []

    def decide(self, cycle: CycleInput) -> Decision:
        self.seen.append(cycle)
        return self.decision


class FixedMarkets(MarketDataLayer):
    async def views(self, market_ids: tuple[int, ...], needs: tuple[CandleNeed, ...], now: datetime) -> tuple[MarketView, ...]:
        candle = Candle(Symbol("SOL", "USDT"), NOW, PRICE, PRICE, PRICE, PRICE, Decimal("1"))
        return tuple(MarketView(market_id, candle.symbol, {need.timeframe: (candle,) for need in needs}, PRICE) for market_id in market_ids)


class Brakes(RiskLayer):
    def __init__(self, reason: str | None = None) -> None:
        self.reason = reason

    async def check_entry(self, entry: Entry, state: StrategyState) -> Blocked | None:
        return Blocked(self.reason) if self.reason else None


class OneUnit(SizingLayer):
    async def size(self, entry: Entry, market: MarketView, state: StrategyState) -> SizedEntry | Blocked:
        return SizedEntry(entry, Decimal("1"), Decimal("2"))


class Book(PortfolioLayer, ExecutionLayer, EventLog):
    """Portfolio, execution and event log in memory: executed orders change the positions at once."""

    def __init__(self, positions: tuple[OpenPosition, ...] = ()) -> None:
        self.positions = positions
        self.events: list[EngineEventRecord] = []

    async def state(self, run_strategy_id: int) -> StrategyState:
        return StrategyState(run_strategy_id, Decimal("1000"), self.positions)

    async def open(self, run_strategy_id: int, sized: SizedEntry) -> None:
        entry = sized.entry
        position = OpenPosition(
            len(self.positions) + 10, entry.market_id, entry.direction, sized.quantity, PRICE, entry.stop_price, PRICE, PRICE, NOW
        )
        self.positions = (*self.positions, position)

    async def close(self, position: OpenPosition, exit_order: Exit) -> None:
        self.positions = tuple(p for p in self.positions if p.position_id != position.position_id)

    async def move_stop(self, position: OpenPosition, move: StopMove) -> None:
        self.positions = tuple(replace(p, stop_price=move.stop_price) if p == position else p for p in self.positions)

    async def record(self, run_strategy_id: int, time: datetime, event: EngineEventRecord) -> None:
        self.events.append(event)

    def kinds(self) -> list[EventType]:
        return [event.event_type for event in self.events]


def _long_position(position_id: int = 1, market_id: int = SOL, stop: str = "95") -> OpenPosition:
    return OpenPosition(position_id, market_id, DirectionType.LONG, Decimal("1"), PRICE, Decimal(stop), PRICE, PRICE, NOW)


async def _run(decision: Decision, book: Book, risk: RiskLayer | None = None) -> FixedStrategy:
    strategy = FixedStrategy(decision)
    layers = CycleLayers(FixedMarkets(), risk or Brakes(), OneUnit(), book, book, book)
    await StrategyCycle(StrategySetup(run_strategy_id=7, market_ids=(SOL, BTC)), strategy, layers).run(NOW)
    return strategy


async def test_strategy_sees_all_its_markets_and_positions() -> None:
    book = Book((_long_position(),))
    strategy = await _run(Decision(), book)
    cycle = strategy.seen[0]
    assert [market.market_id for market in cycle.markets] == [SOL, BTC]
    assert list(cycle.markets[0].candles) == [Timeframe.M5]
    assert cycle.positions == book.positions
    assert book.events == []  # an empty cycle writes nothing


async def test_entry_opens_a_position_and_writes_the_signal() -> None:
    book = Book()
    await _run(Decision(entries=(Entry(BTC, DirectionType.SHORT, Decimal("105"), "double top"),)), book)
    assert [(p.market_id, p.direction) for p in book.positions] == [(BTC, DirectionType.SHORT)]
    assert book.kinds() == [EventType.SIGNAL]
    assert book.events[0].reason == "double top"


async def test_brakes_block_the_entry_with_their_reason() -> None:
    book = Book()
    await _run(Decision(entries=(Entry(SOL, DirectionType.LONG, Decimal("95"), "breakout"),)), book, Brakes("daily loss -3.1%"))
    assert book.positions == ()
    assert book.kinds() == [EventType.SIGNAL, EventType.ENTRY_BLOCKED]
    assert book.events[1].reason == "daily loss -3.1%"


async def test_stop_on_the_wrong_side_is_blocked() -> None:
    book = Book()
    await _run(Decision(entries=(Entry(SOL, DirectionType.LONG, Decimal("101"), "breakout"),)), book)
    assert book.positions == ()
    assert book.events[1].reason == "Stop on the wrong side of the price"


async def test_one_position_per_market() -> None:
    book = Book((_long_position(),))
    await _run(Decision(entries=(Entry(SOL, DirectionType.LONG, Decimal("95"), "again"),)), book)
    assert len(book.positions) == 1
    assert book.events[1].reason == "A position is already open on this market"


async def test_opposite_signal_closes_then_opens_in_the_same_cycle() -> None:
    book = Book((_long_position(),))
    decision = Decision(entries=(Entry(SOL, DirectionType.SHORT, Decimal("105"), "reversal"),), exits=(Exit(1, "reversal"),))
    await _run(decision, book)
    assert [(p.market_id, p.direction) for p in book.positions] == [(SOL, DirectionType.SHORT)]


async def test_stop_moves_only_towards_less_risk() -> None:
    book = Book((_long_position(1, SOL, "95"), _long_position(2, BTC, "95")))
    moves = (StopMove(1, Decimal("99"), "break even"), StopMove(2, Decimal("90"), "wider"))
    await _run(Decision(stop_moves=moves), book)
    assert [p.stop_price for p in book.positions] == [Decimal("99"), Decimal("95")]
    assert book.kinds() == [EventType.STOP_MOVED, EventType.ERROR]
    assert book.events[0].details == {"old_stop": "95", "new_stop": "99"}


async def test_unknown_positions_and_markets_are_logged_as_errors() -> None:
    book = Book()
    decision = Decision(
        entries=(Entry(99, DirectionType.LONG, Decimal("95"), "x"),), exits=(Exit(5, "x"),), stop_moves=(StopMove(6, PRICE, "x"),)
    )
    await _run(decision, book)
    assert book.kinds() == [EventType.ERROR, EventType.ERROR, EventType.ERROR]
