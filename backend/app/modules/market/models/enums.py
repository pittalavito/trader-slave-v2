"""Enums of the market data, used by every layer: tables, services and API."""

from enum import StrEnum

from app.core.models.value_models import Symbol


class AnomalyType(StrEnum):
    GAP = "gap"  # missing candles
    SUSPICIOUS = "suspicious"  # real but odd candles, e.g. a flash crash
    CORRECTED = "corrected"  # a candle the source changed after we stored it


class AnomalyStatus(StrEnum):
    TO_REVIEW = "to_review"
    FILLED = "filled"  # gap filled with approximated candles
    KEPT = "kept"  # left as it is


IMPORT_QUOTE = "USDT"  # every imported pair is quoted in USDT, e.g. BTC/USDT


class ImportCoinType(StrEnum):
    SOL = "SOL"
    BTC = "BTC"
    ETH = "ETH"

    @property
    def symbol(self) -> Symbol:
        return Symbol(self.value, IMPORT_QUOTE)
