"""Data read from ccxt exchanges, validated at the edge: floats become exact Decimals via their text."""

from datetime import UTC, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.core.models.value_models import Symbol
from app.engine.models.market import Candle, Funding


class CcxtCandle(BaseModel):
    """One ccxt OHLCV row: [timestamp ms, open, high, low, close, volume]. Floats become exact Decimals via their text."""

    model_config = ConfigDict(frozen=True)

    timestamp: int
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None  # some markets send no volume

    def to_candle(self, symbol: Symbol) -> Candle:
        open_time = datetime.fromtimestamp(self.timestamp / 1000, tz=UTC)
        return Candle(symbol, open_time, self.open, self.high, self.low, self.close, self.volume or Decimal(0))


class CcxtFunding(BaseModel):
    """One ccxt funding history entry; the other fields of the response are ignored."""

    model_config = ConfigDict(frozen=True, populate_by_name=True)

    timestamp: int
    rate: Decimal = Field(alias="fundingRate")

    def to_funding(self, symbol: Symbol) -> Funding:
        return Funding(symbol, datetime.fromtimestamp(self.timestamp / 1000, tz=UTC), self.rate)
