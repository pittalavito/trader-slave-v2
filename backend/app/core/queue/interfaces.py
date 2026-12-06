"""What long work needs from whoever runs it."""

from typing import Protocol

from app.core.queue.models.queue_models import Progress


class RunControl(Protocol):
    """What long work needs from whoever runs it: a queue message (MessageContext) or a terminal command."""

    async def report_progress(self, progress: Progress) -> None: ...

    async def check_stop(self) -> None: ...
