"""What the market API returns."""

from datetime import datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict

from app.core.models.enums import MarketType
from app.core.queue import QueueStatus
from app.engine.models.market import Candle, Funding
from app.modules.jobs.repositories.models.tables import Job
from app.modules.market.models.enums import AnomalyStatus, AnomalyType
from app.modules.market.repositories.models.columns import AnomalyDetails
from app.modules.market.repositories.models.query_results import MarketSummary
from app.modules.market.repositories.models.tables import DataAnomaly
from app.modules.market.services.models.import_run_models import (
    ANOMALIES_FOUND,
    CANDLES_WRITTEN,
    MARKET_NUMBER,
    MONTH_NUMBER,
    MONTHS_PER_MARKET,
    MarketImportJob,
)


class ImportJobResponse(BaseModel):
    """One market import as the page sees it: request, status, progress and result."""

    model_config = ConfigDict(strict=True)

    id: int
    status: QueueStatus
    request: MarketImportJob
    attempts: int
    is_stop_requested: bool
    progress_done: int
    progress_total: int
    progress_label: str | None
    market_number: int | None  # with month_number and months_per_market: "market 1 of 2, month 3 of 7"
    month_number: int | None
    months_per_market: int | None
    candles_written: int
    anomalies_found: int | None  # known only when the import ends with the quality checks
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    retry_at: datetime | None  # set while waiting for a new attempt after a failure

    @classmethod
    def from_job(cls, job: Job) -> Self:
        counts = job.progress_counts or {}
        return cls(
            id=job.id,
            status=job.status,
            request=MarketImportJob.model_validate(job.payload),
            attempts=job.attempts,
            is_stop_requested=job.stop_requested,
            progress_done=job.progress_done,
            progress_total=job.progress_total,
            progress_label=job.progress_label,
            market_number=counts.get(MARKET_NUMBER),
            month_number=counts.get(MONTH_NUMBER),
            months_per_market=counts.get(MONTHS_PER_MARKET),
            candles_written=counts.get(CANDLES_WRITTEN, 0),
            anomalies_found=counts.get(ANOMALIES_FOUND),
            error=job.error,
            created_at=job.created_at,
            started_at=job.started_at,
            finished_at=job.finished_at,
            retry_at=job.run_after,
        )


class MarketSummaryResponse(BaseModel):
    """What is stored for one market: period, candles and anomalies still waiting for a decision."""

    model_config = ConfigDict(strict=True, from_attributes=True)

    market_id: int
    source: str
    market_type: MarketType
    symbol: str
    first_time: datetime | None
    last_time: datetime | None
    candles: int
    gaps_to_review: int
    suspicious_to_review: int
    locked_until: datetime | None  # end (excluded) of the locked history; None if not locked

    @classmethod
    def from_summary(cls, summary: MarketSummary) -> Self:
        return cls.model_validate(summary)


class MarketLockResponse(BaseModel):
    market_id: int
    locked_until: datetime | None  # None once unlocked


class CandleResponse(BaseModel):
    """One candle of the chart. Prices travel as text, so the exact Decimal value is kept."""

    open_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    approximated: bool

    @classmethod
    def from_candle(cls, candle: Candle) -> Self:
        return cls(
            open_time=candle.open_time,
            open=candle.open,
            high=candle.high,
            low=candle.low,
            close=candle.close,
            volume=candle.volume,
            approximated=candle.approximated,
        )


class FundingResponse(BaseModel):
    time: datetime
    rate: Decimal  # fraction per funding period: 0.0001 = 0.01%

    @classmethod
    def from_funding(cls, funding: Funding) -> Self:
        return cls(time=funding.time, rate=funding.rate)


class AnomalyResponse(BaseModel):
    """One anomaly to review: a gap (start-end both missing) or an odd candle (start = end)."""

    id: int
    anomaly_type: AnomalyType
    status: AnomalyStatus
    start_time: datetime
    end_time: datetime
    details: AnomalyDetails  # shape by type: missing minutes, prices of the odd candle, or old and new prices
    note: str | None

    @classmethod
    def from_anomaly(cls, anomaly: DataAnomaly) -> Self:
        return cls(
            id=anomaly.id,
            anomaly_type=anomaly.anomaly_type,
            status=anomaly.status,
            start_time=anomaly.start_time,
            end_time=anomaly.end_time,
            details=anomaly.details,
            note=anomaly.note,
        )


class AnomalyPageResponse(BaseModel):
    items: list[AnomalyResponse]
    total: int  # all the anomalies to review of the market, not only this page
