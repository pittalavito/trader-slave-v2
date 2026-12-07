"""What the market API receives."""

from datetime import datetime
from typing import Self

from pydantic import BaseModel, Field, model_validator

from app.core.models.enums import Timeframe
from app.modules.market.services.models.import_run_models import MarketImportJob

MAX_CANDLES = 2000  # candles per page: the chart asks for the next page while scrolling


class CandlePageRequest(BaseModel):
    """Query of one page of candles: the `limit` just before `before`, or just after `after`, or the latest ones."""

    timeframe: Timeframe
    before: datetime | None = None
    after: datetime | None = None
    limit: int = Field(default=MAX_CANDLES, ge=1, le=MAX_CANDLES)

    @model_validator(mode="after")
    def _one_direction(self) -> Self:
        if self.before is not None and self.after is not None:
            raise ValueError("give either before or after, not both")
        return self


class AnomalyDecisionRequest(BaseModel):
    note: str = Field(default="", max_length=2000)


class MarketImportRequest(MarketImportJob):
    """The import form: the same fields as the job it queues (coins, market types, start day)."""
