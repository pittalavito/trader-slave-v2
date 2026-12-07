"""Fixed choices of the engine, used by every layer: engine, run tables, services and API.

Names end in `Type` (what something is) or `Status` (where it stands).
"""

from enum import StrEnum


class DirectionType(StrEnum):
    """Direction of a position: it gains when the price goes up (long) or down (short)."""

    LONG = "long"
    SHORT = "short"


class OrderSideType(StrEnum):
    """Direction of an order, as exchanges call it: closing a long is a sell."""

    BUY = "buy"
    SELL = "sell"


class OrderType(StrEnum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


class ExpiryType(StrEnum):
    """What a limit order does when it expires unfilled."""

    CANCEL = "cancel"
    SWITCH_TO_MARKET = "switch_to_market"


class OrderPurposeType(StrEnum):
    ENTRY = "entry"
    EXIT = "exit"
    STOP = "stop"


class OrderStatus(StrEnum):
    PENDING = "pending"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REJECTED = "rejected"


class PositionStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    LIQUIDATED = "liquidated"


class CloseReasonType(StrEnum):
    SIGNAL = "signal"
    STOP = "stop"
    LIQUIDATION = "liquidation"
    EMERGENCY = "emergency"
    END_OF_RUN = "end_of_run"  # still open when a backtest ends: closed at the last price


class EventType(StrEnum):
    """Facts written in the run log."""

    SIGNAL = "signal"
    ENTRY_BLOCKED = "entry_blocked"
    ORDER_SENT = "order_sent"
    ORDER_FILLED = "order_filled"
    ORDER_EXPIRED = "order_expired"
    ORDER_TO_MARKET = "order_to_market"
    STOP_HIT = "stop_hit"
    STOP_MOVED = "stop_moved"
    POSITION_CLOSED = "position_closed"
    LIQUIDATION = "liquidation"
    BRAKE_TRIGGERED = "brake_triggered"
    ERROR = "error"
