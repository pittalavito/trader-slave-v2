"""FastAPI dependencies: they take components from the container. Used in endpoints only."""

from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.code_version import code_version
from app.core.container import Container
from app.core.errors import AuthenticationError, PermissionDeniedError
from app.core.models.enums import RoleType
from app.modules.backtest.services.launch_service import LaunchService
from app.modules.backtest.services.report_service import ReportService
from app.modules.cost_profiles.services.cost_profile_service import CostProfileService
from app.modules.jobs.services.job_service import JobService
from app.modules.market.services.helpers.import_setup import quality_service
from app.modules.market.services.history_service import HistoryService
from app.modules.market.services.quality_service import QualityService
from app.modules.market.services.reader_service import ReaderService
from app.modules.users.repositories.models.tables import User
from app.modules.users.services.user_service import UserService

# httpOnly cookie that carries the access token: the browser sends it, page scripts cannot read it.
ACCESS_COOKIE = "access_token"


def get_container(request: Request) -> Container:
    container: Container = request.app.state.container
    return container


ContainerDep = Annotated[Container, Depends(get_container)]


async def get_session(container: ContainerDep) -> AsyncIterator[AsyncSession]:
    async with container.session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_user_service(container: ContainerDep) -> UserService:
    return UserService(container.session_factory, container.passwords)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]


async def get_current_user(request: Request, container: ContainerDep, users: UserServiceDep) -> User:
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise AuthenticationError("Not logged in", code="not_authenticated")
    payload = container.tokens.decode(token)
    return await users.get_active(payload.user_id)


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: RoleType) -> Any:
    """Dependency that lets through only the given roles, e.g. `dependencies=[require_role(RoleType.ADMIN)]`."""

    async def check(user: CurrentUser) -> User:
        if user.role not in roles:
            raise PermissionDeniedError(
                "Your role cannot do this", code="role_not_allowed", details={"allowed": [role.value for role in roles]}
            )
        return user

    return Depends(check)


def get_job_service(container: ContainerDep) -> JobService:
    return JobService(container.session_factory, container.clock)


JobServiceDep = Annotated[JobService, Depends(get_job_service)]


def get_reader_service(container: ContainerDep) -> ReaderService:
    return ReaderService(container.session_factory)


ReaderServiceDep = Annotated[ReaderService, Depends(get_reader_service)]


def get_history_service(container: ContainerDep, jobs: JobServiceDep) -> HistoryService:
    return HistoryService(container.session_factory, jobs, container.clock)


HistoryServiceDep = Annotated[HistoryService, Depends(get_history_service)]


def get_quality_service(container: ContainerDep) -> QualityService:
    return quality_service(container)


QualityServiceDep = Annotated[QualityService, Depends(get_quality_service)]


def get_launch_service(container: ContainerDep, jobs: JobServiceDep) -> LaunchService:
    settings = container.settings
    return LaunchService(container.session_factory, jobs, container.clock, code_version(settings.code_version, settings.repo_git_dir))


LaunchServiceDep = Annotated[LaunchService, Depends(get_launch_service)]


def get_report_service(container: ContainerDep) -> ReportService:
    return ReportService(container.session_factory)


ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]


def get_cost_profile_service(container: ContainerDep) -> CostProfileService:
    return CostProfileService(container.session_factory)


CostProfileServiceDep = Annotated[CostProfileService, Depends(get_cost_profile_service)]
