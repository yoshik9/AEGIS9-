"""
Telemetry Route — Stub
-----------------------
Placeholder for future telemetry ingestion and query endpoints.
Uncomment and implement as the telemetry collection module is built.

Planned endpoints:
  POST /api/v1/telemetry/ingest   — receive a metric snapshot from the agent
  GET  /api/v1/telemetry/latest   — get the most recent snapshot per host
  GET  /api/v1/telemetry/history  — paginated history for a given host
"""

from fastapi import APIRouter

router = APIRouter(prefix="/telemetry", tags=["Telemetry"])


# ── Placeholder ────────────────────────────────────────────────────────────────
# @router.post("/ingest", ...)
# async def ingest_metrics(...): ...
#
# @router.get("/latest", ...)
# async def get_latest_metrics(...): ...
