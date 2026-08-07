"""
Decision Engine Service Tests
==============================
Tests for app/services/decision_service.py — health score calculation,
severity classification, recommendations, and correlation computation.
"""

import sys
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.schemas.decision import CorrelationRequest, HealthScoreRequest
from app.services.decision_service import DecisionService


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def service() -> DecisionService:
    return DecisionService()


# ── Health Score Tests ────────────────────────────────────────────────────────

def test_health_score_healthy_metrics(service: DecisionService):
    """Low resource utilization should yield a high health score."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=20.0,
        memory_percent=30.0,
        disk_percent=15.0,
    )
    result = service.compute_health_score(req)
    assert result.health_score >= 70.0
    assert result.health_label == "Healthy"


def test_health_score_degraded_metrics(service: DecisionService):
    """High resource utilization should produce a degraded health score."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=85.0,
        memory_percent=90.0,
        disk_percent=70.0,
    )
    result = service.compute_health_score(req)
    assert result.health_score < 75.0


def test_health_score_critical_with_anomaly(service: DecisionService):
    """High anomaly score penalty should push health score toward critical range."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=60.0,
        memory_percent=65.0,
        disk_percent=50.0,
        anomaly_score=0.95,
    )
    result = service.compute_health_score(req)
    assert result.health_score < 80.0
    assert result.anomaly_adjusted is True


def test_health_score_in_valid_range(service: DecisionService):
    """Health score must always be in [0.0, 100.0]."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=100.0,
        memory_percent=100.0,
        disk_percent=100.0,
        anomaly_score=1.0,
    )
    result = service.compute_health_score(req)
    assert 0.0 <= result.health_score <= 100.0


def test_health_score_hostname_preserved(service: DecisionService):
    """Hostname must be passed through to the response."""
    req = HealthScoreRequest(
        hostname="test-host-42",
        cpu_percent=30.0,
        memory_percent=40.0,
        disk_percent=20.0,
    )
    result = service.compute_health_score(req)
    assert result.hostname == "test-host-42"


def test_health_score_severity_breakdown_count(service: DecisionService):
    """Severity breakdown must contain entries for all monitored metrics."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=55.0,
        memory_percent=60.0,
        disk_percent=45.0,
    )
    result = service.compute_health_score(req)
    assert len(result.severity_breakdown) == 3  # cpu, memory, disk


def test_health_score_severity_values_valid(service: DecisionService):
    """Each severity in breakdown must be a valid level."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=55.0,
        memory_percent=60.0,
        disk_percent=45.0,
    )
    result = service.compute_health_score(req)
    for item in result.severity_breakdown:
        assert item.severity in ("low", "medium", "high", "critical")


def test_health_score_with_active_anomalies(service: DecisionService):
    """Active anomalies list should be reflected in evaluated_anomalies_count."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=80.0,
        memory_percent=85.0,
        disk_percent=60.0,
        active_anomalies=[
            {"metric_name": "cpu_percent", "anomaly_score": 0.85},
            {"metric_name": "memory_percent", "anomaly_score": 0.72},
        ],
    )
    result = service.compute_health_score(req)
    assert result.evaluated_anomalies_count == 2


def test_high_severity_produces_recommendations(service: DecisionService):
    """High severity metrics should generate non-empty recommendations."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=95.0,
        memory_percent=92.0,
        disk_percent=50.0,
        anomaly_score=0.88,
    )
    result = service.compute_health_score(req)
    assert len(result.recommendations) > 0


def test_recommendations_have_required_fields(service: DecisionService):
    """Each recommendation must have action, priority, and description."""
    req = HealthScoreRequest(
        hostname="node-01",
        cpu_percent=90.0,
        memory_percent=88.0,
        disk_percent=40.0,
        anomaly_score=0.80,
    )
    result = service.compute_health_score(req)
    for rec in result.recommendations:
        assert rec.action
        assert rec.priority
        assert rec.description


# ── Correlation Tests ─────────────────────────────────────────────────────────

def test_correlation_perfect_positive(service: DecisionService):
    """Identical vectors should yield a Pearson coefficient of ~1.0."""
    vec = [1.0, 2.0, 3.0, 4.0, 5.0]
    req = CorrelationRequest(
        hostname="node-01",
        metric_a_name="cpu_percent",
        metric_b_name="memory_percent",
        metric_a_values=vec,
        metric_b_values=vec,
    )
    result = service.compute_correlation(req)
    assert abs(result.pearson_coefficient - 1.0) < 0.001


def test_correlation_perfect_negative(service: DecisionService):
    """Opposite vectors should yield a coefficient of ~-1.0."""
    a = [1.0, 2.0, 3.0, 4.0, 5.0]
    b = [5.0, 4.0, 3.0, 2.0, 1.0]
    req = CorrelationRequest(
        hostname="node-01",
        metric_a_name="cpu_percent",
        metric_b_name="disk_io",
        metric_a_values=a,
        metric_b_values=b,
    )
    result = service.compute_correlation(req)
    assert abs(result.pearson_coefficient + 1.0) < 0.001


def test_correlation_coefficient_in_range(service: DecisionService):
    """Pearson coefficient must always be in [-1.0, 1.0]."""
    import random
    a = [random.uniform(0, 100) for _ in range(20)]
    b = [random.uniform(0, 100) for _ in range(20)]
    req = CorrelationRequest(
        hostname="node-01",
        metric_a_name="cpu",
        metric_b_name="memory",
        metric_a_values=a,
        metric_b_values=b,
    )
    result = service.compute_correlation(req)
    assert -1.0 <= result.pearson_coefficient <= 1.0


def test_correlation_label_populated(service: DecisionService):
    """correlation_label must be a non-empty string."""
    req = CorrelationRequest(
        hostname="node-01",
        metric_a_name="cpu",
        metric_b_name="memory",
        metric_a_values=[10.0, 20.0, 30.0],
        metric_b_values=[15.0, 25.0, 35.0],
    )
    result = service.compute_correlation(req)
    assert result.correlation_label
    assert result.interpretation


def test_correlation_samples_used(service: DecisionService):
    """samples_used must equal the length of the input vectors."""
    vec = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]
    req = CorrelationRequest(
        hostname="node-01",
        metric_a_name="cpu",
        metric_b_name="disk",
        metric_a_values=vec,
        metric_b_values=vec,
    )
    result = service.compute_correlation(req)
    assert result.samples_used == len(vec)


# ── Recommendations Tests ─────────────────────────────────────────────────────

def test_recommendations_cpu_high(service: DecisionService):
    """CPU high severity must produce recommendations with action codes."""
    recs = service.get_recommendations_for_severity("cpu_percent", "high")
    assert len(recs) > 0
    assert any("CPU" in rec.description.upper() or "THROTTLE" in rec.action.upper() or "SCALE" in rec.action.upper() for rec in recs)


def test_recommendations_memory_critical(service: DecisionService):
    """Memory critical severity must produce memory-related recommendations."""
    recs = service.get_recommendations_for_severity("memory_percent", "critical")
    assert len(recs) > 0


def test_recommendations_low_severity(service: DecisionService):
    """Low severity should still return at least one recommendation (monitor)."""
    recs = service.get_recommendations_for_severity("disk_percent", "low")
    assert len(recs) >= 1
