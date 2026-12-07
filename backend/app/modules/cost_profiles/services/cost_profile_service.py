"""Cost profiles for the admin: list, create, edit and delete.

Runs keep their own copy of the profile taken at launch, so a change here never touches a finished backtest.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import DomainError
from app.modules.cost_profiles.controllers.models.requests import CostProfileRequest
from app.modules.cost_profiles.controllers.models.responses import CostProfileResponse
from app.modules.cost_profiles.repositories.cost_profile_repository import CostProfileRepository
from app.modules.cost_profiles.repositories.models.tables import CostProfile


class CostProfileService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def profiles(self) -> list[CostProfileResponse]:
        """Every profile, by name."""
        async with self._session_factory() as session:
            return [CostProfileResponse.from_profile(profile) for profile in await CostProfileRepository(session).all_by_name()]

    async def create(self, request: CostProfileRequest) -> CostProfileResponse:
        """Raises DomainError (code "profile_name_taken") when another profile has the same name."""
        async with self._session_factory.begin() as session:
            repository = CostProfileRepository(session)
            await _check_name_free(repository, request.name, profile_id=None)
            profile = CostProfile(name=request.name)
            _fill(profile, request)
            repository.add(profile)
            await session.flush()
            await session.refresh(profile)
            return CostProfileResponse.from_profile(profile)

    async def update(self, profile_id: int, request: CostProfileRequest) -> CostProfileResponse:
        """Raises NotFoundError for an unknown profile and DomainError when the new name is taken."""
        async with self._session_factory.begin() as session:
            repository = CostProfileRepository(session)
            profile = await repository.get_one(profile_id)
            await _check_name_free(repository, request.name, profile_id=profile_id)
            _fill(profile, request)
            await session.flush()
            await session.refresh(profile)
            return CostProfileResponse.from_profile(profile)

    async def delete(self, profile_id: int) -> None:
        """Raises NotFoundError for an unknown profile. Old runs keep their copy of it."""
        async with self._session_factory.begin() as session:
            repository = CostProfileRepository(session)
            await repository.delete(await repository.get_one(profile_id))


async def _check_name_free(repository: CostProfileRepository, name: str, profile_id: int | None) -> None:
    same_name = await repository.find_by_name(name)
    if same_name is not None and same_name.id != profile_id:
        raise DomainError("Another cost profile has this name", code="profile_name_taken", details={"name": name})


def _fill(profile: CostProfile, request: CostProfileRequest) -> None:
    """Copies the request into the row; decimals go into the JSON columns as text so they stay exact."""
    profile.name = request.name
    profile.market_type = request.market_type
    profile.maker_fee = request.maker_fee
    profile.taker_fee = request.taker_fee
    profile.default_slippage = request.default_slippage
    profile.slippages = {coin.value: str(value) for coin, value in request.slippages.items()}
    profile.quantity_rules = {
        coin.value: {"step": str(rule.step), "minimum": str(rule.minimum)} for coin, rule in request.quantity_rules.items()
    }
    profile.note = request.note
