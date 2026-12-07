"""Enums of the engine runs, used by every layer: tables, services and API.

Orders, positions and events use the engine enums (app.engine.models.enums).
"""

from enum import StrEnum


class RunType(StrEnum):
    BACKTEST = "backtest"
    SIMULATION = "simulation"
    LIVE = "live"  # real money


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    FINISHED = "finished"
    FAILED = "failed"
    STOPPED = "stopped"


class RunStrategyStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
