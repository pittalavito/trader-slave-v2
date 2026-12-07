"""Id types of the entities: for mypy a UserId is not a PortfolioId, even if both are numbers."""

from typing import NewType

UserId = NewType("UserId", int)
PortfolioId = NewType("PortfolioId", int)
StrategyId = NewType("StrategyId", int)
CommandId = NewType("CommandId", int)
