"""Facts the engine writes in the run log (table `engine_events`). Empty cycles write nothing."""

from dataclasses import dataclass, field

from app.engine.models.enums import EventType


@dataclass(frozen=True, slots=True)
class EngineEventRecord:
    """One fact. `details` holds its numbers as text, e.g. {"stop_price": "93055.11"}."""

    event_type: EventType
    reason: str
    market_id: int | None = None
    position_id: int | None = None
    details: dict[str, str] = field(default_factory=dict)
