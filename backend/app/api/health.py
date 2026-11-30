from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import ContainerDep, SessionDep

router = APIRouter()


@router.get("/health")
async def health(container: ContainerDep, session: SessionDep) -> JSONResponse:
    """Used by Docker and the frontend to check that API and database respond."""
    try:
        await session.execute(text("SELECT 1"))
        database = "ok"
    except (SQLAlchemyError, OSError):  # database down, unreachable or refusing the connection
        database = "unreachable"
    is_ok = database == "ok"
    body = {"status": "ok" if is_ok else "degraded", "database": database, "env": container.settings.app_env}
    return JSONResponse(status_code=200 if is_ok else 503, content=body)
