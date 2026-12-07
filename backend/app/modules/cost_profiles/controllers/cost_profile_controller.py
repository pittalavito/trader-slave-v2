"""Cost profiles for the admin: list, create, edit and delete. Only the admin."""

from fastapi import APIRouter

from app.api.deps import CostProfileServiceDep, require_role
from app.core.models.enums import RoleType
from app.modules.cost_profiles.controllers.models.requests import CostProfileRequest
from app.modules.cost_profiles.controllers.models.responses import CostProfileResponse

router = APIRouter(prefix="/cost-profiles", tags=["cost-profiles"], dependencies=[require_role(RoleType.ADMIN)])


@router.get("")
async def profiles(service: CostProfileServiceDep) -> list[CostProfileResponse]:
    """Every profile, by name."""
    return await service.profiles()


@router.post("", status_code=201)
async def create(body: CostProfileRequest, service: CostProfileServiceDep) -> CostProfileResponse:
    return await service.create(body)


@router.put("/{profile_id}")
async def update(profile_id: int, body: CostProfileRequest, service: CostProfileServiceDep) -> CostProfileResponse:
    """New values of a profile; backtests already launched keep the values they copied."""
    return await service.update(profile_id, body)


@router.delete("/{profile_id}", status_code=204)
async def delete(profile_id: int, service: CostProfileServiceDep) -> None:
    await service.delete(profile_id)
