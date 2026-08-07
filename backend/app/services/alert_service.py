"""
Alert Service
=============
Manages the full alert lifecycle for AEGIS:
  - Generate alerts from ML engine predictions
  - Maintain an in-memory alert history (persisted to DB in a future phase)
  - Provide paginated alert listing with status filtering
  - Track acknowledge / resolve state transitions
  - Produce aggregate alert summary statistics

Design: In this phase the alert history is stored in-memory using a thread-safe
list. When the database integration is complete (Phase 3+), the service methods
will switch to async SQLAlchemy CRUD operations with minimal interface changes.
"""

import logging
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Dict, List, Optional

from app.schemas.alert import (
    AlertCreateRequest,
    AlertListResponse,
    AlertResponse,
    AlertSummaryResponse,
)

logger = logging.getLogger("AEGIS_AlertService")

# ── Alert status constants ─────────────────────────────────────────────────────
STATUS_OPEN = "open"
STATUS_ACKNOWLEDGED = "acknowledged"
STATUS_RESOLVED = "resolved"

# ── Severity levels ranked for sorting ────────────────────────────────────────
_SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1}

# ── Anomaly score threshold above which an alert is auto-generated ─────────────
AUTO_ALERT_SCORE_THRESHOLD: float = 0.60


class AlertService:
    """
    In-memory alert service for the AEGIS platform.

    Stores alerts as dicts internally and exposes Pydantic-typed public methods.
    Thread-safe via a threading.Lock for concurrent FastAPI request handling.
    """

    def __init__(self) -> None:
        self._alerts: List[Dict[str, Any]] = []
        self._lock = Lock()
        logger.info("AlertService initialized (in-memory storage).")

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _to_response(self, alert: Dict[str, Any]) -> AlertResponse:
        """Converts internal dict to AlertResponse schema."""
        return AlertResponse(
            id=alert["id"],
            title=alert["title"],
            description=alert.get("description"),
            severity=alert["severity"],
            status=alert["status"],
            hostname=alert.get("hostname"),
            metric_name=alert.get("metric_name"),
            anomaly_score=alert.get("anomaly_score"),
            source=alert.get("source", "ml_engine"),
            acknowledged_by=alert.get("acknowledged_by"),
            resolved_by=alert.get("resolved_by"),
            resolution_note=alert.get("resolution_note"),
            extra=alert.get("extra", {}),
            created_at=alert["created_at"],
            updated_at=alert["updated_at"],
        )

    # ── Core CRUD ──────────────────────────────────────────────────────────────

    def create_alert(self, request: AlertCreateRequest) -> AlertResponse:
        """
        Creates a new alert and appends it to the alert history.
        """
        now = self._now_iso()
        alert_id = str(uuid.uuid4())

        alert: Dict[str, Any] = {
            "id": alert_id,
            "title": request.title,
            "description": request.description,
            "severity": request.severity,
            "status": STATUS_OPEN,
            "hostname": request.hostname,
            "metric_name": request.metric_name,
            "anomaly_score": request.anomaly_score,
            "source": request.source,
            "acknowledged_by": None,
            "resolved_by": None,
            "resolution_note": None,
            "extra": request.extra,
            "created_at": now,
            "updated_at": now,
        }

        with self._lock:
            self._alerts.append(alert)

        logger.info(
            "Alert created: id=%s title=%r severity=%s host=%s",
            alert_id, request.title, request.severity, request.hostname,
        )
        return self._to_response(alert)

    def generate_alert_from_prediction(
        self,
        hostname: str,
        anomaly_score: float,
        severity: str,
        metric_name: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Optional[AlertResponse]:
        """
        Automatically generates an alert when ML prediction exceeds threshold.
        Returns None if the score is below the auto-alert threshold.
        """
        if anomaly_score < AUTO_ALERT_SCORE_THRESHOLD:
            return None

        severity_label = severity.capitalize()
        metric_label = f"on metric '{metric_name}'" if metric_name else ""
        title = f"[{severity_label}] Anomaly detected on {hostname} {metric_label}".strip()
        description = (
            f"ML model flagged an anomaly with score {anomaly_score:.4f} "
            f"(severity: {severity}) on host '{hostname}'. "
            f"Immediate review is recommended."
        )

        req = AlertCreateRequest(
            title=title,
            description=description,
            severity=severity,
            hostname=hostname,
            metric_name=metric_name,
            anomaly_score=anomaly_score,
            source="ml_engine",
            extra=extra or {},
        )
        return self.create_alert(req)

    def get_alert(self, alert_id: str) -> Optional[AlertResponse]:
        """Retrieves a single alert by ID."""
        with self._lock:
            for alert in self._alerts:
                if alert["id"] == alert_id:
                    return self._to_response(alert)
        return None

    def list_alerts(
        self,
        status_filter: Optional[str] = None,
        severity_filter: Optional[str] = None,
        hostname_filter: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> AlertListResponse:
        """
        Returns a paginated, optionally-filtered list of alerts ordered by
        creation time descending (most recent first).
        """
        with self._lock:
            filtered = list(self._alerts)

        # Apply filters
        if status_filter:
            filtered = [a for a in filtered if a["status"] == status_filter]
        if severity_filter:
            filtered = [a for a in filtered if a["severity"] == severity_filter]
        if hostname_filter:
            filtered = [a for a in filtered if a.get("hostname") == hostname_filter]

        # Sort by severity then created_at descending
        filtered.sort(
            key=lambda a: (_SEVERITY_RANK.get(a["severity"], 0), a["created_at"]),
            reverse=True,
        )

        total = len(filtered)
        start = (page - 1) * page_size
        end = start + page_size
        page_items = filtered[start:end]

        return AlertListResponse(
            alerts=[self._to_response(a) for a in page_items],
            total=total,
            page=page,
            page_size=page_size,
            has_next=end < total,
        )

    def acknowledge_alert(
        self, alert_id: str, acknowledged_by: str, note: Optional[str] = None
    ) -> Optional[AlertResponse]:
        """
        Transitions an alert from OPEN → ACKNOWLEDGED.
        Returns None if the alert does not exist or is already resolved.
        """
        with self._lock:
            for alert in self._alerts:
                if alert["id"] == alert_id:
                    if alert["status"] == STATUS_RESOLVED:
                        logger.warning("Alert %s is already resolved; cannot acknowledge.", alert_id)
                        return self._to_response(alert)
                    alert["status"] = STATUS_ACKNOWLEDGED
                    alert["acknowledged_by"] = acknowledged_by
                    if note:
                        alert["extra"]["ack_note"] = note
                    alert["updated_at"] = self._now_iso()
                    logger.info("Alert %s acknowledged by %s", alert_id, acknowledged_by)
                    return self._to_response(alert)
        return None

    def resolve_alert(
        self, alert_id: str, resolved_by: str, resolution_note: Optional[str] = None
    ) -> Optional[AlertResponse]:
        """
        Transitions an alert to RESOLVED from any active state.
        """
        with self._lock:
            for alert in self._alerts:
                if alert["id"] == alert_id:
                    alert["status"] = STATUS_RESOLVED
                    alert["resolved_by"] = resolved_by
                    alert["resolution_note"] = resolution_note
                    alert["updated_at"] = self._now_iso()
                    logger.info("Alert %s resolved by %s", alert_id, resolved_by)
                    return self._to_response(alert)
        return None

    # ── Summary ────────────────────────────────────────────────────────────────

    def get_summary(self) -> AlertSummaryResponse:
        """
        Returns aggregate counts and a snapshot of the most recent alert.
        """
        with self._lock:
            all_alerts = list(self._alerts)

        total = len(all_alerts)
        open_count = sum(1 for a in all_alerts if a["status"] == STATUS_OPEN)
        ack_count = sum(1 for a in all_alerts if a["status"] == STATUS_ACKNOWLEDGED)
        resolved_count = sum(1 for a in all_alerts if a["status"] == STATUS_RESOLVED)

        severity_counts: Dict[str, int] = defaultdict(int)
        for a in all_alerts:
            severity_counts[a["severity"]] += 1

        most_recent: Optional[AlertResponse] = None
        if all_alerts:
            latest = max(all_alerts, key=lambda a: a["created_at"])
            most_recent = self._to_response(latest)

        return AlertSummaryResponse(
            total=total,
            open=open_count,
            acknowledged=ack_count,
            resolved=resolved_count,
            by_severity=dict(severity_counts),
            most_recent=most_recent,
            generated_at=self._now_iso(),
        )

    @property
    def active_alert_count(self) -> int:
        """Returns the count of currently open and acknowledged (active) alerts."""
        with self._lock:
            return sum(1 for a in self._alerts if a["status"] in (STATUS_OPEN, STATUS_ACKNOWLEDGED))

    @property
    def total_alerts(self) -> int:
        with self._lock:
            return len(self._alerts)


# ── Module-level singleton ─────────────────────────────────────────────────────
_alert_service: Optional[AlertService] = None


def get_alert_service() -> AlertService:
    """
    Returns the shared AlertService singleton.
    Suitable for FastAPI Depends() injection without a DB session.
    """
    global _alert_service
    if _alert_service is None:
        _alert_service = AlertService()
    return _alert_service
