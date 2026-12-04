"""Facts the engine writes in the run log (table `engine_events`). Empty cycles write nothing."""

from dataclasses import dataclass, field
from enum import StrEnum


class EventKind(StrEnum):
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


@dataclass(frozen=True, slots=True)
class EngineEventRecord:
    """One fact. `details` holds its numbers as text, e.g. {"stop_price": "93055.11"}."""

    kind: EventKind
    reason: str
    market_id: int | None = None
    position_id: int | None = None
    details: dict[str, str] = field(default_factory=dict)
