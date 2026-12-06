"""The event log of a backtest."""

from datetime import datetime

from app.engine.interfaces import EventLog
from app.engine.models.events import EngineEventRecord
from app.engine.modes.backtest.models.backtest_models import LoggedEvent


class MemoryLog(EventLog):
    """Keeps the events in memory: they are saved only when the backtest ends well."""

    def __init__(self) -> None:
        self.events: list[LoggedEvent] = []

    async def record(self, run_strategy_id: int, time: datetime, event: EngineEventRecord) -> None:
        self.events.append(LoggedEvent(run_strategy_id, time, event))
