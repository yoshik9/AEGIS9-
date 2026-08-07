"""
Health Service
---------------
Checks the health of each application dependency and returns an aggregated
HealthResponse.  The /health route calls this service — keeping probe logic
out of the route layer makes it testable and reusable.

Future modules can add their own checks by calling `register_check()`.
"""

import time
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.health import ComponentHealth, HealthResponse

logger = get_logger(__name__)
settings = get_settings()

# Process start time — used to compute uptime
_START_TIME = time.monotonic()


async def check_database(db: AsyncSession) -> ComponentHealth:
    """Ping the database with a trivial query and measure latency."""
    start = time.perf_counter()
    try:
        await db.execute(text("SELECT 1"))
        latency_ms = (time.perf_counter() - start) * 1000
        return ComponentHealth(name="database", status="ok", latency_ms=round(latency_ms, 2))
    except Exception as exc:
        logger.warning("Database health check failed", extra={"error": str(exc)})
        return ComponentHealth(name="database", status="down", detail=str(exc))


async def get_health(db: AsyncSession) -> HealthResponse:
    """Aggregate all component checks into a single HealthResponse."""
    components: list[ComponentHealth] = [
        await check_database(db),
        # Future: await check_redis(redis_client), await check_ml_engine(), etc.
    ]

    # Roll up: any "down" → down, any "degraded" → degraded, else ok
    statuses = {c.status for c in components}
    if "down" in statuses:
        overall = "down"
    elif "degraded" in statuses:
        overall = "degraded"
    else:
        overall = "ok"

    return HealthResponse(
        status=overall,
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(tz=timezone.utc),
        components=components,
        uptime_seconds=round(time.monotonic() - _START_TIME, 1),
    )
