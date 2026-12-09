"""Table of the long jobs (market imports now, backtests later), run one at a time by the jobs process."""

from app.core.queue import HasProgress, QueueMessage, Stoppable
from app.db.base import Base


class Job(QueueMessage, HasProgress, Stoppable, Base):
    __tablename__ = "jobs"
