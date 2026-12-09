"""Results of queries that are not a table (projections)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReasonCount:
    """How many events of one kind share the same reason, e.g. 4476 entries blocked by the daily brake."""

    reason: str
    count: int
