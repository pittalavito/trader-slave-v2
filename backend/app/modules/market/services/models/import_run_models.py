"""Data of the market import run: the job it runs from the queue, its counters and totals, and the plan of markets."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.models.enums import MarketType
from app.core.models.value_models import Period, Symbol
from app.core.queue import MessageType
from app.modules.market.models.enums import ImportCoinType

IMPORT_SOURCE = "binance"  # every import comes from Binance (archive + API)


OLDEST_IMPORT_DATE = date(2017, 1, 1)  # Binance has no data before 2017


CANDLES_WRITTEN = "candles_written"  # names of the counters of an import job


ANOMALIES_FOUND = "anomalies_found"


MARKET_NUMBER = "market_number"  # which market is being imported (1 = first of the request)


MONTH_NUMBER = "month_number"  # which month of that market (1 = the month of the start date)


MONTHS_PER_MARKET = "months_per_market"  # months of each market, the current one included


class MarketImportJob(BaseModel):
    """What to import: coins, spot and/or perpetual, from which day (UTC) up to now."""

    model_config = ConfigDict(frozen=True)

    coins: list[ImportCoinType] = Field(min_length=1)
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


MARKET_IMPORT = MessageType("market_import", MarketImportJob)


@dataclass(frozen=True, slots=True)
class ImportTotals:
    candles_written: int
    anomalies_found: int


@dataclass(frozen=True, slots=True)
class MarketsPlan:
    """The markets of one run and the months each one spans, to compute the progress."""

    markets: list[tuple[Symbol, MarketType]]
    period: Period
    months_per_market: int

    @property
    def total_months(self) -> int:
        return len(self.markets) * self.months_per_market

    def months_done(self, market_index: int, month: datetime) -> int:
        """Months done once `month` of the market at `market_index` is saved."""
        start = self.period.start
        return market_index * self.months_per_market + months_between(start, month) + 1


def months_between(start: datetime, end: datetime) -> int:
    """Whole calendar months from the month of `start` to the month of `end` (0 if they are the same month)."""
    return (end.year - start.year) * 12 + end.month - start.month
