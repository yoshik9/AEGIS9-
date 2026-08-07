"""
Alert Service Tests
====================
Tests for app/services/alert_service.py — alert creation, history management,
status transitions (acknowledge/resolve), filtering, and summary generation.
"""

import sys
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.schemas.alert import AlertCreateRequest
from app.services.alert_service import AlertService


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def service() -> AlertService:
    """Fresh AlertService with empty history for each test."""
    return AlertService()


def _make_request(
    title: str = "Test Alert",
    severity: str = "medium",
    hostname: str = "node-01",
    anomaly_score: float = 0.72,
) -> AlertCreateRequest:
    return AlertCreateRequest(
        title=title,
        description=f"Test description for {title}",
        severity=severity,
        hostname=hostname,
        anomaly_score=anomaly_score,
        source="test",
    )


# ── Create Alert Tests ────────────────────────────────────────────────────────

def test_create_alert_returns_response(service: AlertService):
    """create_alert should return an AlertResponse with a valid UUID."""
    req = _make_request()
    result = service.create_alert(req)
    assert result.id
    assert len(result.id) == 36  # UUID format


def test_create_alert_status_open(service: AlertService):
    """Newly created alerts must have status 'open'."""
    req = _make_request()
    result = service.create_alert(req)
    assert result.status == "open"


def test_create_alert_title_preserved(service: AlertService):
    """Alert title should be exactly as submitted."""
    req = _make_request(title="High Memory Usage Detected")
    result = service.create_alert(req)
    assert result.title == "High Memory Usage Detected"


def test_create_alert_severity_preserved(service: AlertService):
    """Alert severity should be exactly as submitted."""
    req = _make_request(severity="critical")
    result = service.create_alert(req)
    assert result.severity == "critical"


def test_create_multiple_alerts_increments_history(service: AlertService):
    """Creating multiple alerts should accumulate in history."""
    for i in range(5):
        service.create_alert(_make_request(title=f"Alert {i}"))
    assert service.total_alerts == 5


# ── Get / List Tests ──────────────────────────────────────────────────────────

def test_get_alert_by_id(service: AlertService):
    """get_alert should return the correct alert by its UUID."""
    created = service.create_alert(_make_request(title="Find Me"))
    found = service.get_alert(created.id)
    assert found is not None
    assert found.id == created.id
    assert found.title == "Find Me"


def test_get_alert_not_found(service: AlertService):
    """get_alert should return None for a non-existent UUID."""
    result = service.get_alert("00000000-0000-0000-0000-000000000000")
    assert result is None


def test_list_alerts_empty_service(service: AlertService):
    """Empty service should return empty alert list with total=0."""
    result = service.list_alerts()
    assert result.total == 0
    assert result.alerts == []


def test_list_alerts_returns_all(service: AlertService):
    """list_alerts should return all created alerts."""
    for i in range(3):
        service.create_alert(_make_request(title=f"Alert {i}", severity="low"))
    result = service.list_alerts()
    assert result.total == 3
    assert len(result.alerts) == 3


def test_list_alerts_status_filter(service: AlertService):
    """Filter by status should return only matching alerts."""
    service.create_alert(_make_request(title="Open One"))
    service.create_alert(_make_request(title="Open Two"))
    result = service.list_alerts(status_filter="open")
    assert result.total == 2
    assert all(a.status == "open" for a in result.alerts)


def test_list_alerts_severity_filter(service: AlertService):
    """Filter by severity should return only matching alerts."""
    service.create_alert(_make_request(severity="critical"))
    service.create_alert(_make_request(severity="low"))
    service.create_alert(_make_request(severity="critical"))
    result = service.list_alerts(severity_filter="critical")
    assert result.total == 2
    assert all(a.severity == "critical" for a in result.alerts)


def test_list_alerts_hostname_filter(service: AlertService):
    """Filter by hostname should return only matching alerts."""
    service.create_alert(_make_request(hostname="node-01"))
    service.create_alert(_make_request(hostname="node-02"))
    result = service.list_alerts(hostname_filter="node-01")
    assert result.total == 1
    assert result.alerts[0].hostname == "node-01"


def test_list_alerts_pagination(service: AlertService):
    """Pagination should split results correctly."""
    for i in range(10):
        service.create_alert(_make_request(title=f"Alert {i}"))
    page1 = service.list_alerts(page=1, page_size=4)
    page2 = service.list_alerts(page=2, page_size=4)
    assert len(page1.alerts) == 4
    assert len(page2.alerts) == 4
    assert page1.has_next is True
    assert page1.total == 10


# ── Status Transition Tests ───────────────────────────────────────────────────

def test_acknowledge_alert(service: AlertService):
    """Acknowledging an alert should change its status and set acknowledged_by."""
    created = service.create_alert(_make_request())
    result = service.acknowledge_alert(created.id, acknowledged_by="ops-team")
    assert result.status == "acknowledged"
    assert result.acknowledged_by == "ops-team"


def test_resolve_alert(service: AlertService):
    """Resolving an alert should set status to resolved."""
    created = service.create_alert(_make_request())
    result = service.resolve_alert(
        created.id, resolved_by="ops-team", resolution_note="Fixed by restarting service."
    )
    assert result.status == "resolved"
    assert result.resolved_by == "ops-team"
    assert result.resolution_note == "Fixed by restarting service."


def test_acknowledge_nonexistent_alert(service: AlertService):
    """Acknowledging a non-existent alert should return None."""
    result = service.acknowledge_alert("00000000-0000-0000-0000-000000000000", "ops")
    assert result is None


def test_resolve_nonexistent_alert(service: AlertService):
    """Resolving a non-existent alert should return None."""
    result = service.resolve_alert("00000000-0000-0000-0000-000000000000", "ops")
    assert result is None


def test_status_transitions_reflect_in_list(service: AlertService):
    """Status changes should be reflected when listing alerts."""
    created = service.create_alert(_make_request())
    service.acknowledge_alert(created.id, acknowledged_by="admin")
    result = service.list_alerts(status_filter="acknowledged")
    assert result.total == 1
    assert result.alerts[0].id == created.id


# ── Auto-Generate Alert Tests ─────────────────────────────────────────────────

def test_auto_alert_generated_above_threshold(service: AlertService):
    """generate_alert_from_prediction should create an alert when score is high."""
    result = service.generate_alert_from_prediction(
        hostname="node-01",
        anomaly_score=0.85,
        severity="high",
    )
    assert result is not None
    assert result.status == "open"
    assert result.anomaly_score == 0.85


def test_auto_alert_not_generated_below_threshold(service: AlertService):
    """generate_alert_from_prediction should return None for low anomaly scores."""
    result = service.generate_alert_from_prediction(
        hostname="node-01",
        anomaly_score=0.30,
        severity="low",
    )
    assert result is None
    assert service.total_alerts == 0


# ── Summary Tests ─────────────────────────────────────────────────────────────

def test_summary_empty_service(service: AlertService):
    """Summary on empty service should have all zeros."""
    summary = service.get_summary()
    assert summary.total == 0
    assert summary.open == 0
    assert summary.acknowledged == 0
    assert summary.resolved == 0
    assert summary.most_recent is None


def test_summary_counts_match_alerts(service: AlertService):
    """Summary counts should correctly reflect alert state distribution."""
    a1 = service.create_alert(_make_request(title="Alert-A1"))
    a2 = service.create_alert(_make_request(title="Alert-A2"))
    a3 = service.create_alert(_make_request(title="Alert-A3"))

    service.acknowledge_alert(a2.id, "ops")
    service.resolve_alert(a3.id, "ops")

    summary = service.get_summary()
    assert summary.total == 3
    assert summary.open == 1
    assert summary.acknowledged == 1
    assert summary.resolved == 1


def test_summary_severity_breakdown(service: AlertService):
    """Summary.by_severity must correctly count alerts by severity."""
    service.create_alert(_make_request(severity="critical"))
    service.create_alert(_make_request(severity="critical"))
    service.create_alert(_make_request(severity="high"))
    service.create_alert(_make_request(severity="low"))

    summary = service.get_summary()
    assert summary.by_severity.get("critical", 0) == 2
    assert summary.by_severity.get("high", 0) == 1
    assert summary.by_severity.get("low", 0) == 1


def test_active_alert_count_excludes_resolved(service: AlertService):
    """active_alert_count should exclude resolved alerts."""
    a1 = service.create_alert(_make_request(title="Active"))
    a2 = service.create_alert(_make_request(title="Resolved"))
    service.resolve_alert(a2.id, "ops")
    assert service.active_alert_count == 1
