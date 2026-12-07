"""Market data chart for the admin: candles in pages, funding, and the anomalies to review with their decision."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import QualityServiceDep, ReaderServiceDep, require_role
from app.core.models.enums import RoleType
from app.core.models.value_models import Period
from app.modules.market.controllers.models.requests import AnomalyDecisionRequest, CandlePageRequest
from app.modules.market.controllers.models.responses import AnomalyPageResponse, AnomalyResponse, CandleResponse, FundingResponse
from app.modules.market.models.enums import AnomalyStatus
from app.modules.market.repositories.models.query_params import CandlePageQuery

MAX_ANOMALIES = 100

router = APIRouter(prefix="/market", tags=["market chart"], dependencies=[require_role(RoleType.ADMIN)])


@router.get("/{market_id}/candles")
async def candles(market_id: int, query: Annotated[CandlePageRequest, Query()], reader: ReaderServiceDep) -> list[CandleResponse]:
    """Candles in time order: the `limit` just before `before`, or just after `after`, or the latest ones."""
    page = CandlePageQuery(market_id, query.timeframe, query.before, query.after, query.limit)
    return [CandleResponse.from_candle(candle) for candle in await reader.candle_page(page)]


@router.get("/{market_id}/funding")
async def funding(market_id: int, start: datetime, end: datetime, reader: ReaderServiceDep) -> list[FundingResponse]:
    """Funding rates of the period, in time order; empty for a spot market."""
    return [FundingResponse.from_funding(item) for item in await reader.market_funding(market_id, Period(start, end))]


@router.get("/{market_id}/anomalies")
async def anomalies(
    market_id: int,
    quality: QualityServiceDep,
    limit: Annotated[int, Query(ge=1, le=MAX_ANOMALIES)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AnomalyPageResponse:
    """The anomalies of the market still to review, oldest first."""
    items, total = await quality.to_review(market_id, limit, offset)
    return AnomalyPageResponse(items=[AnomalyResponse.from_anomaly(item) for item in items], total=total)


@router.post("/anomalies/{anomaly_id}/fill")
async def fill_gap(anomaly_id: int, body: AnomalyDecisionRequest, quality: QualityServiceDep) -> AnomalyResponse:
    """Fills a gap with flat approximated candles at the previous close (gaps only, not in a locked history)."""
    return AnomalyResponse.from_anomaly(await quality.decide(anomaly_id, AnomalyStatus.FILLED, body.note))


@router.post("/anomalies/{anomaly_id}/keep")
async def keep_anomaly(anomaly_id: int, body: AnomalyDecisionRequest, quality: QualityServiceDep) -> AnomalyResponse:
    """Leaves the candles as they are."""
    return AnomalyResponse.from_anomaly(await quality.decide(anomaly_id, AnomalyStatus.KEPT, body.note))
