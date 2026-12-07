"""Shapes of the JSON columns of `cost_profiles`. Decimal values are written as text, so the exact value survives the round trip."""

from typing import TypedDict


class QuantityRule(TypedDict):  # quantities the exchange accepts for one coin: multiples of `step`, at least `minimum`
    step: str
    minimum: str
