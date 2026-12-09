from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.core.models.value_models import Symbol
from app.engine.execution.simulated.book import SimulatedBook
from app.engine.execution.simulated.models.book_models import MarketSetup
from app.engine.interfaces import EventLog
from app.engine.models.decisions import Entry, Exit, LimitOrder, SizedEntry, StopMove
from app.engine.models.enums import CloseReasonType, DirectionType, EventType, ExpiryType
from app.engine.models.events import EngineEventRecord
from app.engine.models.market import Candle
from app.engine.risk.margin import liquidation_price

T0 = datetime(2025, 3, 1, 10, 0, tzinfo=UTC)
PERP, SPOT, STRATEGY = 1, 2, 7
CAPITAL = Decimal("10000")
TAKER, MAKER, SLIP = Decimal("0.0005"), Decimal("0.0002"), Decimal("0.001")
MARKETS = {PERP: MarketSetup(True, MAKER, TAKER, SLIP), SPOT: MarketSetup(False, MAKER, TAKER, SLIP)}


class Recorder(EventLog):
    def __init__(self) -> None:
        self.events: list[EngineEventRecord] = []

    async def record(self, run_strategy_id: int, time: datetime, event: EngineEventRecord) -> None:
        self.events.append(event)

    def kinds(self) -> list[EventType]:
        return [event.event_type for event in self.events]


def _candle(minute: int, prices: str) -> Candle:
    """Open, high, low and close of one minute, e.g. "100 101 99 100"."""
    o, h, lo, c = (Decimal(v) for v in prices.split())
    return Candle(Symbol("SOL", "USDT"), T0 + timedelta(minutes=minute), o, h, lo, c, Decimal("1000"))


def _book() -> tuple[SimulatedBook, Recorder]:
    recorder = Recorder()
    return SimulatedBook(MARKETS, {STRATEGY: CAPITAL}, recorder, T0), recorder


def _sized(direction: DirectionType, stop: str, market: int = PERP, order: LimitOrder | None = None) -> SizedEntry:
    entry = (
        Entry(market, direction, Decimal(stop), "test entry")
        if order is None
        else Entry(market, direction, Decimal(stop), "test entry", order)
    )
    return SizedEntry(entry, Decimal("10"), Decimal("2"))


async def _open_long(book: SimulatedBook) -> None:
    await book.open(STRATEGY, _sized(DirectionType.LONG, "95"))
    await book.on_minute({PERP: _candle(0, "100 100 100 100")})


async def test_market_entry_fills_at_next_open_with_slippage_and_fee() -> None:
    book, recorder = _book()
    await _open_long(book)
    state = await book.state(STRATEGY)
    position = state.positions[0]
    price = Decimal("100") * (1 + SLIP)
    fee = 10 * price * TAKER
    assert position.entry_price == price
    assert book.cash(STRATEGY) == CAPITAL - 10 * price / 2 - fee
    assert recorder.kinds() == [EventType.ORDER_SENT, EventType.ORDER_FILLED]


async def test_stop_exits_at_the_stop_price() -> None:
    book, _ = _book()
    await _open_long(book)
    await book.on_minute({PERP: _candle(1, "99 99 94 96")})
    trade = book.closed_trades(STRATEGY)[0]
    assert trade.close_reason == CloseReasonType.STOP
    assert trade.exit_price == Decimal("95") * (1 - SLIP)
    (last_close,) = (await book.state(STRATEGY)).last_closes
    assert (last_close.market_id, last_close.close_reason, last_close.closed_at) == (PERP, CloseReasonType.STOP, trade.closed_at)


async def test_stop_gap_exits_at_the_open() -> None:
    book, _ = _book()
    await _open_long(book)
    await book.on_minute({PERP: _candle(1, "92 93 91 92")})
    assert book.closed_trades(STRATEGY)[0].exit_price == Decimal("92") * (1 - SLIP)


async def test_gap_beyond_liquidation_loses_the_margin() -> None:
    book, recorder = _book()
    await _open_long(book)
    entry = (await book.state(STRATEGY)).positions[0].entry_price
    assert liquidation_price(DirectionType.LONG, entry, Decimal(2)) < Decimal("60")
    await book.on_minute({PERP: _candle(1, "40 41 39 40")})
    trade = book.closed_trades(STRATEGY)[0]
    assert trade.close_reason == CloseReasonType.LIQUIDATION
    assert trade.net_pnl == -trade.position.margin - trade.position.fees
    assert EventType.LIQUIDATION in recorder.kinds()


async def test_net_pnl_matches_the_cash_change() -> None:
    book, _ = _book()
    await _open_long(book)
    position = (await book.state(STRATEGY)).positions[0]
    await book.close(position, Exit(position.position_id, "target"))
    await book.on_minute({PERP: _candle(1, "110 110 109 110")})
    trade = book.closed_trades(STRATEGY)[0]
    assert trade.close_reason == CloseReasonType.SIGNAL
    assert book.cash(STRATEGY) == CAPITAL + trade.net_pnl


async def test_limit_fills_only_beyond_the_price() -> None:
    book, _ = _book()
    limit = LimitOrder(Decimal("98"), timedelta(minutes=5), ExpiryType.CANCEL)
    await book.open(STRATEGY, _sized(DirectionType.LONG, "95", order=limit))
    await book.on_minute({PERP: _candle(0, "100 100 98 99")})  # touches 98: not enough
    assert (await book.state(STRATEGY)).positions == ()
    await book.on_minute({PERP: _candle(1, "99 99 97.5 98")})
    position = (await book.state(STRATEGY)).positions[0]
    assert position.entry_price == Decimal("98")


async def test_expired_limit_is_cancelled_or_switched_to_market() -> None:
    book, recorder = _book()
    cancel = LimitOrder(Decimal("90"), timedelta(minutes=1), ExpiryType.CANCEL)
    to_market = LimitOrder(Decimal("90"), timedelta(minutes=1), ExpiryType.SWITCH_TO_MARKET)
    await book.open(STRATEGY, _sized(DirectionType.LONG, "85", order=cancel))
    await book.open(STRATEGY, _sized(DirectionType.LONG, "85", market=SPOT, order=to_market))
    await book.on_minute({PERP: _candle(0, "100 100 99 100"), SPOT: _candle(0, "100 100 99 100")})
    assert EventType.ORDER_EXPIRED in recorder.kinds()
    assert EventType.ORDER_TO_MARKET in recorder.kinds()
    await book.on_minute({SPOT: _candle(1, "101 101 100 101")})
    positions = (await book.state(STRATEGY)).positions
    assert [(p.market_id, p.entry_price) for p in positions] == [(SPOT, Decimal("101") * (1 + SLIP))]


async def test_same_minute_stop_and_profit_exit_assumes_the_stop() -> None:
    book, recorder = _book()
    await _open_long(book)
    position = (await book.state(STRATEGY)).positions[0]
    target = LimitOrder(Decimal("105"), timedelta(hours=1), ExpiryType.CANCEL)
    await book.close(position, Exit(position.position_id, "target", target))
    await book.on_minute({PERP: _candle(1, "100 106 94 100")})
    trade = book.closed_trades(STRATEGY)[0]
    assert trade.close_reason == CloseReasonType.STOP
    assert trade.is_ambiguous_minute
    assert recorder.events[-2].details["ambiguous_minute"] == "true"


async def test_moved_stop_is_used() -> None:
    book, _ = _book()
    await _open_long(book)
    position = (await book.state(STRATEGY)).positions[0]
    await book.move_stop(position, StopMove(position.position_id, Decimal("99"), "break even"))
    await book.on_minute({PERP: _candle(1, "100 100 98 99")})
    assert book.closed_trades(STRATEGY)[0].exit_price == Decimal("99") * (1 - SLIP)


async def test_funding_long_pays_with_positive_rate() -> None:
    book, _ = _book()
    await _open_long(book)
    cash = book.cash(STRATEGY)
    await book.on_funding(PERP, Decimal("0.0001"), T0 + timedelta(hours=8))
    assert book.cash(STRATEGY) == cash - 10 * Decimal("100") * Decimal("0.0001")


async def test_short_on_spot_and_missing_capital_are_refused() -> None:
    book, recorder = _book()
    await book.open(STRATEGY, _sized(DirectionType.SHORT, "105", market=SPOT))
    await book.open(STRATEGY, replace(_sized(DirectionType.LONG, "95"), quantity=Decimal("1000")))
    await book.on_minute({PERP: _candle(0, "100 100 100 100"), SPOT: _candle(0, "100 100 100 100")})
    assert (await book.state(STRATEGY)).positions == ()
    assert [e.reason for e in recorder.events if e.event_type == EventType.ERROR] == ["Short entries need a perpetual market"]
    assert [e.reason for e in recorder.events if e.event_type == EventType.ENTRY_BLOCKED] == ["Not enough free capital for the entry"]


async def test_close_all_at_the_end_of_the_run() -> None:
    book, _ = _book()
    await _open_long(book)
    await book.on_minute({PERP: _candle(1, "101 103 100 102")})
    await book.close_all()
    trade = book.closed_trades(STRATEGY)[0]
    assert trade.close_reason == CloseReasonType.END_OF_RUN
    assert trade.exit_price == Decimal("102") * (1 - SLIP)
    assert trade.position.highest_price == Decimal("103")
