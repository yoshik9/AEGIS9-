"""
Alerts Route
-------------
Implements the alert lifecycle management endpoints for AEGIS.

Endpoints:
  GET    /api/v1/alerts                — paginated alert list with optional filters
  GET    /api/v1/alerts/summary        — aggregate alert statistics
  POST   /api/v1/alerts                — manually create an alert
  GET    /api/v1/alerts/{alert_id}     — retrieve a single alert
  PATCH  /api/v1/alerts/{alert_id}/ack      — acknowledge an open alert
  PATCH  /api/v1/alerts/{alert_id}/resolve  — resolve an alert

Architecture:
  All business logic is in AlertService (app/services/alert_service.py).
  Routes handle HTTP concerns only: validation, status codes, 404 handling.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.exceptions import ResourceNotFoundError
from app.schemas.alert import (
    AlertAcknowledgeRequest,
    AlertCreateRequest,
    AlertListResponse,
    AlertResponse,
    AlertResolveRequest,
    AlertSummaryResponse,
)
from app.services.alert_service import AlertService, get_alert_service

router = APIRouter(prefix="/alerts", tags=["Alerts"])


# ── List / Filter ─────────────────────────────────────────────────────────────

@router.get(
    "",
    response_model=AlertListResponse,
    summary="List alerts with optional filtering",
    description=(
        "Returns a paginated list of all alerts, ordered by severity then creation time "
        "(most recent first). Optionally filter by status, severity, or hostname."
    ),
)
async def list_alerts(
    status_filter: Optional[str] = Query(
        None,
        alias="status",
        pattern="^(open|acknowledged|resolved)$",
        description="Filter by alert status: open | acknowledged | resolved",
    ),
    severity_filter: Optional[str] = Query(
        None,
        alias="severity",
        pattern="^(low|medium|high|critical)$",
        description="Filter by severity level",
    ),
    hostname: Optional[str] = Query(None, description="Filter by hostname"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Number of alerts per page"),
    alert_service: AlertService = Depends(get_alert_service),
) -> AlertListResponse:
    return alert_service.list_alerts(
        status_filter=status_filter,
        severity_filter=severity_filter,
        hostname_filter=hostname,
        page=page,
        page_size=page_size,
    )


# ── Summary ───────────────────────────────────────────────────────────────────

@router.get(
    "/summary",
    response_model=AlertSummaryResponse,
    summary="Get alert summary statistics",
    description="Returns aggregate counts of open, acknowledged, and resolved alerts grouped by severity.",
)
async def get_alert_summary(
    alert_service: AlertService = Depends(get_alert_service),
) -> AlertSummaryResponse:
    return alert_service.get_summary()


# ── Create ────────────────────────────────────────────────────────────────────

@router.post(
    "",
    response_model=AlertResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Manually create an alert",
    description="Creates an alert manually (e.g. from an external monitoring rule or operator trigger).",
)
async def create_alert(
    request: AlertCreateRequest,
    alert_service: AlertService = Depends(get_alert_service),
) -> AlertResponse:
    return alert_service.create_alert(request)


# ── Get Single ────────────────────────────────────────────────────────────────

@router.get(
    "/{alert_id}",
    response_model=AlertResponse,
    summary="Retrieve a single alert by ID",
)
async def get_alert(
    alert_id: str,
    alert_service: AlertService = Depends(get_alert_service),
) -> AlertResponse:
    alert = alert_service.get_alert(alert_id)
    if alert is None:
        raise ResourceNotFoundError("Alert", alert_id)
    return alert


# ── Acknowledge ───────────────────────────────────────────────────────────────

@router.patch(
    "/{alert_id}/ack",
    response_model=AlertResponse,
    summary="Acknowledge an open alert",
    description=(
        "Transitions the alert from OPEN to ACKNOWLEDGED. "
        "Use this when an operator has seen the alert and is actively investigating."
    ),
)
async def acknowledge_alert(
    alert_id: str,
    request: AlertAcknowledgeRequest,
    alert_service: AlertService = Depends(get_alert_service),
) -> AlertResponse:
    result = alert_service.acknowledge_alert(
        alert_id=alert_id,
        acknowledged_by=request.acknowledged_by,
        note=request.note,
    )
    if result is None:
        raise ResourceNotFoundError("Alert", alert_id)
    return result


# ── Resolve ───────────────────────────────────────────────────────────────────

@router.patch(
    "/{alert_id}/resolve",
    response_model=AlertResponse,
    summary="Resolve an alert",
    description=(
        "Marks the alert as RESOLVED. "
        "Should be called once the underlying anomaly has been remediated."
    ),
)
async def resolve_alert(
    alert_id: str,
    request: AlertResolveRequest,
    alert_service: AlertService = Depends(get_alert_service),
) -> AlertResponse:
    result = alert_service.resolve_alert(
        alert_id=alert_id,
        resolved_by=request.resolved_by,
        resolution_note=request.resolution_note,
    )
    if result is None:
        raise ResourceNotFoundError("Alert", alert_id)
    return result
