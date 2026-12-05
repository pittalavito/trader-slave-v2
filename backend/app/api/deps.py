"""FastAPI dependencies: they take components from the container. Used in endpoints only."""

from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.container import Container
from app.core.errors import AuthenticationError, PermissionDeniedError
from app.core.security import Role
from app.modules.backtest.services.launch_service import BacktestLauncher
from app.modules.backtest.services.report_service import BacktestReports
from app.modules.jobs.services.job_service import JobService
from app.modules.market.services.history_service import MarketHistory
from app.modules.market.services.import_setup import quality_checker
from app.modules.market.services.quality_service import QualityChecker
from app.modules.market.services.reader_service import MarketDataReader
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


def get_users(container: ContainerDep) -> UserService:
    return UserService(container.session_factory, container.passwords)


UsersDep = Annotated[UserService, Depends(get_users)]


async def get_current_user(request: Request, container: ContainerDep, users: UsersDep) -> User:
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise AuthenticationError("Not logged in", code="not_authenticated")
    payload = container.tokens.decode(token)
    return await users.get_active(payload.user_id)


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: Role) -> Any:
    """Dependency that lets through only the given roles, e.g. `dependencies=[require_role(Role.ADMIN)]`."""

    async def check(user: CurrentUser) -> User:
        if user.role not in roles:
            raise PermissionDeniedError(
                "Your role cannot do this", code="role_not_allowed", details={"allowed": [role.value for role in roles]}
            )
        return user

    return Depends(check)


def get_jobs(container: ContainerDep) -> JobService:
    return JobService(container.session_factory, container.clock)


JobsDep = Annotated[JobService, Depends(get_jobs)]


def get_market_reader(container: ContainerDep) -> MarketDataReader:
    return MarketDataReader(container.session_factory)


MarketReaderDep = Annotated[MarketDataReader, Depends(get_market_reader)]


def get_market_history(container: ContainerDep, jobs: JobsDep) -> MarketHistory:
    return MarketHistory(container.session_factory, jobs, container.clock)


MarketHistoryDep = Annotated[MarketHistory, Depends(get_market_history)]


def get_quality_checker(container: ContainerDep) -> QualityChecker:
    return quality_checker(container)


QualityDep = Annotated[QualityChecker, Depends(get_quality_checker)]


def get_backtest_launcher(container: ContainerDep, jobs: JobsDep) -> BacktestLauncher:
    return BacktestLauncher(container.session_factory, jobs, container.clock, container.settings.code_version)


BacktestLauncherDep = Annotated[BacktestLauncher, Depends(get_backtest_launcher)]


def get_backtest_reports(container: ContainerDep) -> BacktestReports:
    return BacktestReports(container.session_factory)


BacktestReportsDep = Annotated[BacktestReports, Depends(get_backtest_reports)]
