"""Data of the market area that enters or leaves the API (and the payload of the market import job)."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.queue import QueueStatus
from app.core.types import MarketType, Symbol, Timeframe
from app.engine.contract.models import Candle, Funding
from app.modules.jobs.repositories.models.tables import Job
from app.modules.market.repositories.models.query_results import MarketSummary
from app.modules.market.repositories.models.tables import AnomalyDetails, AnomalyKind, AnomalyStatus, DataAnomaly

IMPORT_SOURCE = "binance"  # every import comes from Binance (archive + API)
IMPORT_QUOTE = "USDT"  # every imported pair is quoted in USDT, e.g. BTC/USDT
OLDEST_IMPORT_DATE = date(2017, 1, 1)  # Binance has no data before 2017
CANDLES_WRITTEN = "candles_written"  # names of the counters of an import job
ANOMALIES_FOUND = "anomalies_found"
MARKET_NUMBER = "market_number"  # which market is being imported (1 = first of the request)
MONTH_NUMBER = "month_number"  # which month of that market (1 = the month of the start date)
MONTHS_PER_MARKET = "months_per_market"  # months of each market, the current one included


class ImportCoin(StrEnum):
    SOL = "SOL"
    BTC = "BTC"
    ETH = "ETH"

    @property
    def symbol(self) -> Symbol:
        return Symbol(self.value, IMPORT_QUOTE)


class MarketImportRequest(BaseModel):
    """What to import: coins, spot and/or perpetual, from which day (UTC) up to now."""

    model_config = ConfigDict(frozen=True)

    coins: list[ImportCoin] = Field(min_length=1)
    market_types: list[MarketType] = Field(min_length=1)
    since: date = Field(ge=OLDEST_IMPORT_DATE)

    @model_validator(mode="after")
    def _no_duplicates(self) -> Self:
        if len(set(self.coins)) != len(self.coins) or len(set(self.market_types)) != len(self.market_types):
            raise ValueError("coins and market_types must not repeat")
        return self

    def markets(self) -> list[tuple[Symbol, MarketType]]:
        """Every (pair, market type) to import, in a stable order."""
        return [(coin.symbol, market_type) for coin in self.coins for market_type in self.market_types]


class ImportJobOut(BaseModel):
    """One market import as the page sees it: request, status, progress and result."""

    model_config = ConfigDict(strict=True)

    id: int
    status: QueueStatus
    request: MarketImportRequest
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
            request=MarketImportRequest.model_validate(job.payload),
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


class MarketSummaryOut(BaseModel):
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


class MarketLockOut(BaseModel):
    market_id: int
    locked_until: datetime | None  # None once unlocked


MAX_CANDLES = 2000  # candles per page: the chart asks for the next page while scrolling


class CandlePageIn(BaseModel):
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


class CandleOut(BaseModel):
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


class FundingOut(BaseModel):
    time: datetime
    rate: Decimal  # fraction per funding period: 0.0001 = 0.01%

    @classmethod
    def from_funding(cls, funding: Funding) -> Self:
        return cls(time=funding.time, rate=funding.rate)


class AnomalyOut(BaseModel):
    """One anomaly to review: a gap (start-end both missing) or an odd candle (start = end)."""

    id: int
    kind: AnomalyKind
    status: AnomalyStatus
    start_time: datetime
    end_time: datetime
    details: AnomalyDetails  # shape by kind: missing minutes, prices of the odd candle, or old and new prices
    note: str | None

    @classmethod
    def from_anomaly(cls, anomaly: DataAnomaly) -> Self:
        return cls(
            id=anomaly.id,
            kind=anomaly.kind,
            status=anomaly.status,
            start_time=anomaly.start_time,
            end_time=anomaly.end_time,
            details=anomaly.details,
            note=anomaly.note,
        )


class AnomalyPageOut(BaseModel):
    items: list[AnomalyOut]
    total: int  # all the anomalies to review of the market, not only this page


class AnomalyDecisionIn(BaseModel):
    note: str = Field(default="", max_length=2000)
