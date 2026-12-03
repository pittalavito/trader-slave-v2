"""Price rules of the simulated execution, on 1-minute candles. Pure functions, no state.

Decisions behind them (engine design, 3-4/12/2026):
- market orders fill at the open of the next minute, plus slippage, with the taker fee;
- limit orders fill all or nothing, only if the minute goes beyond the limit (touching is not enough), maker fee;
- a stop exits at the stop price, or at the open when the minute opens already beyond it (honest gaps);
- liquidation loses the whole isolated margin; liquidation price as in the old project: entry x (1 -/+ 0.9 / leverage).
"""

from decimal import Decimal

from app.engine.models import Candle, Side

LIQUIDATION_MARGIN_SHARE = Decimal("0.9")  # share of the margin that can be lost before liquidation


def with_slippage(price: Decimal, is_buy: bool, slippage: Decimal) -> Decimal:
    """Buying pays more, selling gets less."""
    return price * (1 + slippage) if is_buy else price * (1 - slippage)


def is_limit_filled(limit_price: Decimal, is_buy: bool, candle: Candle) -> bool:
    """A buy limit fills if the minute trades below it, a sell limit if it trades above it."""
    return candle.low < limit_price if is_buy else candle.high > limit_price


def stop_exit_price(side: Side, stop_price: Decimal, candle: Candle) -> Decimal | None:
    """Price before slippage at which the stop exits in this minute, or None if the stop is not touched."""
    if side == Side.LONG:
        if candle.open <= stop_price:
            return candle.open
        return stop_price if candle.low <= stop_price else None
    if candle.open >= stop_price:
        return candle.open
    return stop_price if candle.high >= stop_price else None


def liquidation_price(side: Side, entry_price: Decimal, leverage: Decimal) -> Decimal:
    share = LIQUIDATION_MARGIN_SHARE / leverage
    return entry_price * (1 - share) if side == Side.LONG else entry_price * (1 + share)


def is_gap_liquidation(side: Side, liquidation: Decimal, candle: Candle) -> bool:
    """The minute opens already beyond the liquidation price: the stop could not be filled before it."""
    return candle.open <= liquidation if side == Side.LONG else candle.open >= liquidation


def price_pnl(side: Side, quantity: Decimal, entry_price: Decimal, exit_price: Decimal) -> Decimal:
    """Profit or loss from the price move alone, before costs."""
    move = exit_price - entry_price if side == Side.LONG else entry_price - exit_price
    return move * quantity


def funding_payment(side: Side, notional: Decimal, rate: Decimal) -> Decimal:
    """What the position pays (+) or receives (-) at one funding time: with a positive rate longs pay shorts."""
    payment = notional * rate
    return payment if side == Side.LONG else -payment
