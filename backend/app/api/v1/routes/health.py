"""
Health Route
-------------
GET /api/v1/health

Returns the overall service status and per-component health checks.
Returns HTTP 200 when status is "ok" or "degraded".
Returns HTTP 503 when status is "down" (critical dependency unavailable).

This endpoint is intentionally dependency-injected and thin —
all logic lives in app.services.health_service.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.health import HealthResponse
from app.services.health_service import get_health

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service health check",
    description=(
        "Returns the health status of AEGIS and all its dependencies. "
        "Designed to be polled by load balancers and monitoring tools."
    ),
)
async def health_check(
    db: AsyncSession = Depends(get_db),
) -> HealthResponse:
    result = await get_health(db)

    if result.status == "down":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result.model_dump(mode="json"),
        )

    return result
