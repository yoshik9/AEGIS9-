"""
Alert Schemas
=============
Pydantic request/response models for the alert lifecycle APIs.

Endpoints:
  GET    /api/v1/alerts              — paginated list
  GET    /api/v1/alerts/summary      — aggregate counts
  POST   /api/v1/alerts              — create alert manually
  GET    /api/v1/alerts/{id}         — single alert detail
  PATCH  /api/v1/alerts/{id}/ack     — acknowledge alert
  PATCH  /api/v1/alerts/{id}/resolve — resolve alert
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── Request Schemas ────────────────────────────────────────────────────────────

class AlertCreateRequest(BaseModel):
    """Manually create an alert (e.g. from external trigger or ML engine)."""
    title: str = Field(..., min_length=3, max_length=255, description="Short descriptive alert title")
    description: Optional[str] = Field(None, description="Detailed alert description")
    severity: str = Field(
        default="low",
        pattern="^(low|medium|high|critical)$",
        description="Severity: low | medium | high | critical",
    )
    hostname: Optional[str] = Field(None, description="Host that triggered the alert")
    metric_name: Optional[str] = Field(None, description="Metric that caused the alert (e.g. cpu_percent)")
    anomaly_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Associated ML anomaly score")
    source: str = Field(default="manual", description="Alert source: manual | ml_engine | rule")
    extra: Dict[str, Any] = Field(default_factory=dict, description="Additional context key-value pairs")


class AlertAcknowledgeRequest(BaseModel):
    """Request body for PATCH /api/v1/alerts/{id}/ack."""
    acknowledged_by: str = Field(..., min_length=1, max_length=255, description="Operator who acknowledged the alert")
    note: Optional[str] = Field(None, description="Optional acknowledgement note")


class AlertResolveRequest(BaseModel):
    """Request body for PATCH /api/v1/alerts/{id}/resolve."""
    resolved_by: str = Field(..., min_length=1, max_length=255, description="Operator who resolved the alert")
    resolution_note: Optional[str] = Field(None, description="Description of how the issue was resolved")


# ── Response Schemas ───────────────────────────────────────────────────────────

class AlertResponse(BaseModel):
    """Single alert response record."""
    id: str = Field(..., description="Unique alert UUID")
    title: str
    description: Optional[str] = None
    severity: str = Field(..., description="low | medium | high | critical")
    status: str = Field(..., description="open | acknowledged | resolved")
    hostname: Optional[str] = None
    metric_name: Optional[str] = None
    anomaly_score: Optional[float] = None
    source: str = "ml_engine"
    acknowledged_by: Optional[str] = None
    resolved_by: Optional[str] = None
    resolution_note: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(..., description="UTC ISO-8601 creation timestamp")
    updated_at: str = Field(..., description="UTC ISO-8601 last update timestamp")


class AlertSummaryResponse(BaseModel):
    """
    Aggregate alert statistics for the dashboard summary panel.
    """
    total: int = Field(..., description="Total alerts in history")
    open: int = Field(..., description="Currently open / unacknowledged alerts")
    acknowledged: int = Field(..., description="Acknowledged alerts pending resolution")
    resolved: int = Field(..., description="Resolved (closed) alerts")
    by_severity: Dict[str, int] = Field(
        default_factory=dict,
        description="Counts keyed by severity: low, medium, high, critical",
    )
    most_recent: Optional[AlertResponse] = Field(
        None, description="The most recently created alert record"
    )
    generated_at: str = Field(..., description="UTC ISO-8601 timestamp of this summary")


class AlertListResponse(BaseModel):
    """Paginated alert list response."""
    alerts: List[AlertResponse] = Field(default_factory=list)
    total: int = Field(..., description="Total alerts matching the filter")
    page: int = Field(default=1, description="Current page number")
    page_size: int = Field(default=20, description="Alerts per page")
    has_next: bool = Field(default=False)
