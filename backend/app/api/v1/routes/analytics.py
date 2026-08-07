"""
Analytics Route — Stub
-----------------------
Planned endpoints for the analytics module.

These routes expose pre-computed trend, statistics, and forecast data
to the frontend dashboard. The heavy computation happens in the top-level
`analytics/` module; the service layer calls into it and returns results.

Planned endpoints:
  GET /api/v1/analytics/trends        — metric trends over a time window
  GET /api/v1/analytics/statistics    — descriptive stats (mean, p95, etc.)
  GET /api/v1/analytics/forecast      — short-term metric forecasts
  GET /api/v1/analytics/health-score  — per-host composite health score
"""

from fastapi import APIRouter

router = APIRouter(prefix="/analytics", tags=["Analytics"])

# ── Implement in Phase 3 ───────────────────────────────────────────────────────
# @router.get("/trends", ...)
# async def get_trends(hostname: str, window_minutes: int = 60): ...

# @router.get("/statistics", ...)
# async def get_statistics(hostname: str, metric: str): ...

# @router.get("/forecast", ...)
# async def get_forecast(hostname: str, metric: str, horizon_minutes: int = 30): ...

# @router.get("/health-score", ...)
# async def get_health_score(hostname: str): ...
