"""
API v1 Router
--------------
Aggregates all v1 route modules into a single router that main.py mounts at /api/v1.

To add a new module:
    1. Create  app/api/v1/routes/my_module.py  with a `router` variable.
    2. Import it here and call  v1_router.include_router(my_module.router)

Current routes:
    /health       — service health check
    /telemetry    — metric ingestion and history
    /analytics    — trends, statistics, forecasts
    /ml           — model training, inference, anomalies
    /alerts       — alert lifecycle management
    /decision     — decision-support engine output
    /reports      — report generation and download
"""

from fastapi import APIRouter

from app.api.v1.routes import (
    alerts,
    analytics,
    decision,
    health,
    ml,
    reports,
    telemetry,
)

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(health.router)
v1_router.include_router(telemetry.router)
v1_router.include_router(analytics.router)
v1_router.include_router(ml.router)
v1_router.include_router(alerts.router)
v1_router.include_router(decision.router)
v1_router.include_router(reports.router)
