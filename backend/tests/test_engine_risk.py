from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.errors import ValidationError
from app.core.models.value_models import Symbol
from app.engine.execution.simulated.book import SimulatedBook
from app.engine.execution.simulated.models.book_models import MarketSetup
from app.engine.interfaces import EventLog
from app.engine.models.decisions import Blocked, Entry, LimitOrder, SizedEntry, StrategyState
from app.engine.models.enums import DirectionType, ExpiryType
from app.engine.models.events import EngineEventRecord
from app.engine.models.market import Candle, MarketView
from app.engine.risk.brakes import Brakes
from app.engine.risk.models.risk_models import MarketRules, PortfolioLimits, StrategyLimits
from app.engine.risk.sizing import RiskSizing

T0 = datetime(2025, 3, 1, 23, 50, tzinfo=UTC)
PERP, SPOT, OTHER_PERP = 1, 2, 3
STRATEGY, OTHER = 7, 8
SOL_RULES = MarketRules(is_perpetual=True, quantity_step=Decimal("0.1"), min_quantity=Decimal(1))
RULES = {PERP: SOL_RULES, OTHER_PERP: SOL_RULES, SPOT: MarketRules(False, Decimal("0.1"), Decimal(1))}
NO_COSTS = MarketSetup(True, Decimal(0), Decimal(0), Decimal(0))
SETUPS = {PERP: NO_COSTS, OTHER_PERP: NO_COSTS, SPOT: MarketSetup(False, Decimal(0), Decimal(0), Decimal(0))}


class NoLog(EventLog):
    async def record(self, run_strategy_id: int, time: datetime, event: EngineEventRecord) -> None:
        return None


def _sizing(leverage: str = "3") -> RiskSizing:
    return RiskSizing({STRATEGY: StrategyLimits(Decimal(leverage))}, RULES, Decimal(3))


def _market(market_id: int = PERP, price: str = "100") -> MarketView:
    return MarketView(market_id, Symbol("SOL", "USDT"), {}, Decimal(price))


def _state(capital: str = "10000") -> StrategyState:
    return StrategyState(STRATEGY, Decimal(capital), ())


async def _size(
    stop: str, *, market_id: int = PERP, capital: str = "10000", direction: DirectionType = DirectionType.LONG
) -> SizedEntry | Blocked:
    entry = Entry(market_id, direction, Decimal(stop), "test")
    return await _sizing().size(entry, _market(market_id), _state(capital))


async def test_quantity_comes_from_the_risk_per_trade() -> None:
    sized = await _size("95")  # 1% of 10000 = 100, 5 per unit
    assert isinstance(sized, SizedEntry)
    assert (sized.quantity, sized.leverage, sized.is_reduced) == (Decimal(20), Decimal(3), False)


async def test_position_too_big_is_reduced_to_capital_times_leverage_less_the_headroom() -> None:
    sized = await _size("99.8")  # 500 units wanted, 300 allowed with 3x, 297 after the 1% headroom
    assert isinstance(sized, SizedEntry)
    assert (sized.quantity, sized.is_reduced) == (Decimal(297), True)
    fill = Decimal("100.5")  # the price moved 0.5% before the fill
    margin_and_fee = sized.quantity * fill / 3 + sized.quantity * fill * Decimal("0.0005")
    assert margin_and_fee < Decimal(10000)


async def test_quantity_is_rounded_down_to_the_step() -> None:
    sized = await _size("95.74")  # 23.47 units
    assert isinstance(sized, SizedEntry)
    assert sized.quantity == Decimal("23.4")


async def test_below_the_minimum_does_not_start() -> None:
    assert await _size("80", capital="1000") == Blocked("Quantity below the market minimum")  # 0.5 SOL


async def test_stop_beyond_liquidation_does_not_start() -> None:
    assert await _size("65") == Blocked("Stop beyond the liquidation price")  # 3x liquidates at 70
    assert await _size("135", direction=DirectionType.SHORT) == Blocked("Stop beyond the liquidation price")


async def test_spot_uses_no_leverage() -> None:
    sized = await _size("99.8", market_id=SPOT)
    assert isinstance(sized, SizedEntry)
    assert (sized.quantity, sized.leverage) == (Decimal(99), Decimal(1))  # 100 at 1x, less the 1% headroom


async def test_limit_entries_are_sized_at_the_limit_price() -> None:
    limit = LimitOrder(Decimal("98"), timedelta(minutes=5), ExpiryType.CANCEL)
    sized = await _sizing().size(Entry(PERP, DirectionType.LONG, Decimal("96"), "test", limit), _market(), _state())
    assert isinstance(sized, SizedEntry)
    assert sized.quantity == Decimal(50)


def test_leverage_above_the_cap_is_refused() -> None:
    with pytest.raises(ValidationError):
        _sizing("4")


def _candle(minute: int, price: str) -> Candle:
    value = Decimal(price)
    return Candle(Symbol("SOL", "USDT"), T0 + timedelta(minutes=minute), value, value, value, value, Decimal(1000))


def _book_and_brakes(portfolio: PortfolioLimits | None = None) -> tuple[SimulatedBook, Brakes]:
    book = SimulatedBook(SETUPS, {STRATEGY: Decimal(10000), OTHER: Decimal(10000)}, NoLog(), T0)
    limits = {STRATEGY: StrategyLimits(Decimal(1)), OTHER: StrategyLimits(Decimal(1))}
    return book, Brakes(book, limits, portfolio or PortfolioLimits())


async def _buy(book: SimulatedBook, strategy_id: int, market_id: int, quantity: str) -> None:
    entry = Entry(market_id, DirectionType.LONG, Decimal(1), "test")
    await book.open(strategy_id, SizedEntry(entry, Decimal(quantity), Decimal(1)))


async def _check(brakes: Brakes, strategy_id: int = STRATEGY) -> Blocked | None:
    return await brakes.check_entry(Entry(PERP, DirectionType.LONG, Decimal(90), "test"), StrategyState(strategy_id, Decimal(10000), ()))


async def test_strategy_brake_counts_open_losses_and_lasts_until_midnight() -> None:
    book, brakes = _book_and_brakes()
    await _buy(book, STRATEGY, PERP, "50")
    await book.on_minute({PERP: _candle(0, "100")})
    await book.on_minute({PERP: _candle(1, "93")})  # open loss 350 = 3.5%
    assert await _check(brakes) == Blocked("Daily loss brake of the strategy: no new entries until midnight UTC")
    assert await _check(brakes, OTHER) is None
    await book.on_minute({PERP: _candle(2, "100")})  # recovered, still blocked today
    assert await _check(brakes) is not None
    await book.on_minute({PERP: _candle(9, "100")})  # the 23:59 minute closes at midnight
    assert await _check(brakes) is None


async def test_portfolio_brake_on_the_total() -> None:
    book, brakes = _book_and_brakes(PortfolioLimits(daily_loss_limit=Decimal("0.02"), max_open_positions=None))
    await _buy(book, STRATEGY, PERP, "25")
    await _buy(book, OTHER, OTHER_PERP, "25")
    await book.on_minute({PERP: _candle(0, "100"), OTHER_PERP: _candle(0, "100")})
    await book.on_minute({PERP: _candle(1, "90"), OTHER_PERP: _candle(1, "90")})  # 250 each: 2.5% each, 2.5% total
    braked = Blocked("Daily loss brake of the portfolio: no new entries until midnight UTC")
    assert await _check(brakes) == braked
    assert await _check(brakes, OTHER) == braked


async def test_waiting_entries_take_a_place() -> None:
    book, brakes = _book_and_brakes(PortfolioLimits(max_open_positions=2))
    await _buy(book, STRATEGY, PERP, "1")
    await book.on_minute({PERP: _candle(0, "100")})
    await _buy(book, OTHER, OTHER_PERP, "1")  # sent, not filled yet
    assert await _check(brakes) == Blocked("Open positions limit of the portfolio reached")


class Captured(EventLog):
    def __init__(self) -> None:
        self.events: list[EngineEventRecord] = []

    async def record(self, run_strategy_id: int, time: datetime, event: EngineEventRecord) -> None:
        self.events.append(event)


async def test_reduced_size_is_written_in_the_log() -> None:
    log = Captured()
    book = SimulatedBook(SETUPS, {STRATEGY: Decimal(10000)}, log, T0)
    sized = await _size("99.8")
    assert isinstance(sized, SizedEntry)
    await book.open(STRATEGY, sized)
    assert "size_reduced" in log.events[0].details
