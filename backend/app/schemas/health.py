"""
Health Check Schemas
---------------------
Request/response types for the /health endpoint.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ComponentHealth(BaseModel):
    """Status of an individual sub-system (database, cache, ML engine, etc.)"""
    name: str
    status: Literal["ok", "degraded", "down"]
    latency_ms: float | None = None
    detail: str | None = None


class HealthResponse(BaseModel):
    """
    Response body for GET /health.

    The `status` field at the top level is the rolled-up status:
      - "ok"       → all components healthy
      - "degraded" → some components degraded but service is responding
      - "down"     → critical component unavailable (returns HTTP 503)
    """
    status: Literal["ok", "degraded", "down"]
    app_name: str
    version: str
    environment: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    components: list[ComponentHealth] = Field(default_factory=list)
    uptime_seconds: float | None = None
