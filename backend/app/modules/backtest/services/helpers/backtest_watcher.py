"""Connects the backtest runner of the engine to the jobs queue: progress in the job row, stop from the page."""

from app.core.queue import Progress, RunControl
from app.engine.modes.backtest.interfaces import RunWatcher
from app.engine.modes.backtest.models.backtest_models import BacktestProgress


class QueueWatcher(RunWatcher):
    def __init__(self, control: RunControl) -> None:
        self._control = control

    async def report_progress(self, progress: BacktestProgress) -> None:
        counts = {"trades": progress.closed_trades}
        await self._control.report_progress(Progress(progress.done_days, progress.total_days, progress.label, counts))

    async def check_stop(self) -> None:
        """Raises StopRequested (app.core.queue) when someone asked to stop the job."""
        await self._control.check_stop()
