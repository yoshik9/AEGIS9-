"""
Telemetry Schemas
------------------
The canonical data contract for system metrics across the whole project.

These schemas are the single source of truth — the frontend TypeScript types
in `frontend/src/types/telemetry.ts` mirror this structure exactly.

Collection layer (psutil) → fills TelemetryPayload
API layer                 → accepts / returns TelemetryPayload
ML layer                  → reads TelemetryPayload fields
Database layer            → MetricSnapshot stores these values + raw_metrics
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ── Sub-metric schemas ─────────────────────────────────────────────────────────

class CPUMetrics(BaseModel):
    percent: float = Field(..., ge=0, le=100, description="Overall CPU usage %")
    per_core: list[float] = Field(default_factory=list, description="Per-core usage %")
    frequency_mhz: float | None = None
    load_avg_1m: float | None = Field(None, description="1-minute load average")
    load_avg_5m: float | None = Field(None, description="5-minute load average")
    load_avg_15m: float | None = Field(None, description="15-minute load average")


class MemoryMetrics(BaseModel):
    total_bytes: int
    available_bytes: int
    used_bytes: int
    percent: float = Field(..., ge=0, le=100)
    swap_total_bytes: int = 0
    swap_used_bytes: int = 0
    swap_percent: float = Field(default=0.0, ge=0, le=100)


class DiskMetrics(BaseModel):
    total_bytes: int
    used_bytes: int
    free_bytes: int
    percent: float = Field(..., ge=0, le=100)
    mount_point: str = "/"
    read_bytes: int = 0
    write_bytes: int = 0


class NetworkMetrics(BaseModel):
    bytes_sent: int = 0
    bytes_recv: int = 0
    packets_sent: int = 0
    packets_recv: int = 0
    errors_in: int = 0
    errors_out: int = 0


class ProcessMetrics(BaseModel):
    total: int = 0
    running: int = 0
    sleeping: int = 0
    zombie: int = 0


# ── Top-level payload ──────────────────────────────────────────────────────────

class TelemetryPayload(BaseModel):
    """
    One complete system telemetry reading.

    This is what psutil collection produces and what the API expects/returns.
    All timestamps are UTC ISO-8601.
    """
    hostname: str = Field(..., description="Source machine hostname")
    collected_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="UTC timestamp of collection",
    )
    agent_version: str = Field(default="0.1.0", description="Telemetry agent version")

    cpu: CPUMetrics
    memory: MemoryMetrics
    disk: DiskMetrics
    network: NetworkMetrics
    processes: ProcessMetrics = Field(default_factory=ProcessMetrics)

    # Arbitrary extra fields the collection agent may add without a schema change
    extra: dict[str, Any] = Field(default_factory=dict)


class TelemetryIngestRequest(BaseModel):
    """Request body for POST /api/v1/telemetry/ingest."""
    payload: TelemetryPayload


class TelemetrySnapshotResponse(BaseModel):
    """Minimal response returned after a successful ingest."""
    id: str
    hostname: str
    collected_at: datetime
    cpu_percent: float
    memory_percent: float
    disk_percent: float
