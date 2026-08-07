"""
Prediction & Decision API Integration Tests
============================================
End-to-end HTTP tests for:
  POST /api/v1/ml/predict
  GET  /api/v1/ml/system-status
  POST /api/v1/decision/health-score
  POST /api/v1/decision/correlations
  GET  /api/v1/decision/recommendations
  GET  /api/v1/alerts
  GET  /api/v1/alerts/summary
  POST /api/v1/alerts
  GET  /api/v1/alerts/{id}
  PATCH /api/v1/alerts/{id}/ack
  PATCH /api/v1/alerts/{id}/resolve
"""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture(scope="module")
def app():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
    from app.main import create_app
    return create_app()


@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


# ── /api/v1/ml/predict ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_predict_returns_200(client: AsyncClient):
    """Valid telemetry payload should return 200 with prediction fields."""
    resp = await client.post("/api/v1/ml/predict", json={
        "hostname": "test-node",
        "telemetry": {
            "cpu": {"percent": 45.0},
            "memory": {"percent": 55.0},
            "disk": {"percent": 30.0},
        },
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "prediction" in data
    assert "is_anomaly" in data
    assert "anomaly_score" in data
    assert "severity" in data
    assert "confidence" in data
    assert "model_metadata" in data
    assert "inference_time_ms" in data


@pytest.mark.asyncio
async def test_predict_anomaly_score_range(client: AsyncClient):
    """anomaly_score must be in [0.0, 1.0]."""
    resp = await client.post("/api/v1/ml/predict", json={
        "hostname": "node-01",
        "telemetry": {"cpu": {"percent": 75.0}},
    })
    assert resp.status_code == 200
    score = resp.json()["anomaly_score"]
    assert 0.0 <= score <= 1.0


@pytest.mark.asyncio
async def test_predict_severity_valid_value(client: AsyncClient):
    """severity must be one of the four defined levels."""
    resp = await client.post("/api/v1/ml/predict", json={
        "hostname": "node-01",
        "telemetry": {"memory": {"percent": 80.0}},
    })
    assert resp.status_code == 200
    assert resp.json()["severity"] in ("low", "medium", "high", "critical")


@pytest.mark.asyncio
async def test_predict_with_feature_list(client: AsyncClient):
    """Flat numeric feature list should also be accepted."""
    resp = await client.post("/api/v1/ml/predict", json={
        "hostname": "node-02",
        "telemetry": [0.5] * 20,
    })
    assert resp.status_code == 200
    assert "prediction" in resp.json()


@pytest.mark.asyncio
async def test_predict_missing_telemetry_returns_422(client: AsyncClient):
    """Missing 'telemetry' field should return HTTP 422."""
    resp = await client.post("/api/v1/ml/predict", json={"hostname": "node-01"})
    assert resp.status_code == 422


# ── /api/v1/ml/system-status ─────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_system_status_returns_200(client: AsyncClient):
    """system-status should always return 200 with status fields."""
    resp = await client.get("/api/v1/ml/system-status")
    assert resp.status_code == 200
    data = resp.json()
    assert "platform_status" in data
    assert "model_status" in data
    assert "active_alerts" in data
    assert "total_predictions_served" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_system_status_platform_field_valid(client: AsyncClient):
    """platform_status should be one of: ok | degraded | down."""
    resp = await client.get("/api/v1/ml/system-status")
    assert resp.json()["platform_status"] in ("ok", "degraded", "down")


# ── /api/v1/decision/health-score ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_health_score_returns_200(client: AsyncClient):
    """Valid metric input should return 200 with health_score."""
    resp = await client.post("/api/v1/decision/health-score", json={
        "hostname": "node-01",
        "cpu_percent": 60.0,
        "memory_percent": 55.0,
        "disk_percent": 40.0,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "health_score" in data
    assert "health_label" in data
    assert "overall_severity" in data
    assert "recommendations" in data
    assert "severity_breakdown" in data


@pytest.mark.asyncio
async def test_health_score_range(client: AsyncClient):
    """Health score must be in [0, 100]."""
    resp = await client.post("/api/v1/decision/health-score", json={
        "hostname": "node-01",
        "cpu_percent": 80.0,
        "memory_percent": 85.0,
        "disk_percent": 70.0,
        "anomaly_score": 0.7,
    })
    assert resp.status_code == 200
    score = resp.json()["health_score"]
    assert 0.0 <= score <= 100.0


@pytest.mark.asyncio
async def test_health_score_missing_required_field_returns_422(client: AsyncClient):
    """Missing required metrics should return 422."""
    resp = await client.post("/api/v1/decision/health-score", json={"hostname": "node-01"})
    assert resp.status_code == 422


# ── /api/v1/decision/correlations ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_correlations_returns_200(client: AsyncClient):
    """Valid correlation request should return 200 with coefficient."""
    resp = await client.post("/api/v1/decision/correlations", json={
        "hostname": "node-01",
        "metric_a_name": "cpu_percent",
        "metric_b_name": "memory_percent",
        "metric_a_values": [10.0, 20.0, 30.0, 40.0, 50.0],
        "metric_b_values": [15.0, 25.0, 35.0, 45.0, 55.0],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "pearson_coefficient" in data
    assert "correlation_label" in data
    assert "interpretation" in data


# ── /api/v1/decision/recommendations ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_recommendations_returns_200(client: AsyncClient):
    """Recommendation query should return a list of actions."""
    resp = await client.get("/api/v1/decision/recommendations?metric_name=cpu_percent&severity=high")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0


@pytest.mark.asyncio
async def test_recommendations_invalid_severity_returns_422(client: AsyncClient):
    """Invalid severity query param should return 422."""
    resp = await client.get("/api/v1/decision/recommendations?metric_name=cpu_percent&severity=extreme")
    assert resp.status_code == 422


# ── /api/v1/alerts ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_alert_list_returns_200(client: AsyncClient):
    """GET /alerts should return 200 with an alert list structure."""
    resp = await client.get("/api/v1/alerts")
    assert resp.status_code == 200
    data = resp.json()
    assert "alerts" in data
    assert "total" in data
    assert "page" in data


@pytest.mark.asyncio
async def test_alert_summary_returns_200(client: AsyncClient):
    """GET /alerts/summary should return 200 with count fields."""
    resp = await client.get("/api/v1/alerts/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert "open" in data
    assert "acknowledged" in data
    assert "resolved" in data


@pytest.mark.asyncio
async def test_create_alert_returns_201(client: AsyncClient):
    """POST /alerts should return 201 with alert id."""
    resp = await client.post("/api/v1/alerts", json={
        "title": "Test API Alert",
        "severity": "high",
        "hostname": "api-test-node",
        "anomaly_score": 0.78,
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["status"] == "open"
    assert data["severity"] == "high"


@pytest.mark.asyncio
async def test_get_alert_by_id(client: AsyncClient):
    """POST then GET by id should return the same alert."""
    create_resp = await client.post("/api/v1/alerts", json={
        "title": "Retrieve Me",
        "severity": "medium",
    })
    alert_id = create_resp.json()["id"]
    get_resp = await client.get(f"/api/v1/alerts/{alert_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == alert_id


@pytest.mark.asyncio
async def test_get_alert_not_found_returns_404(client: AsyncClient):
    """GET with a non-existent id should return 404."""
    resp = await client.get("/api/v1/alerts/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_acknowledge_alert(client: AsyncClient):
    """PATCH /ack should transition alert to acknowledged status."""
    create_resp = await client.post("/api/v1/alerts", json={"title": "Ack Me", "severity": "high"})
    alert_id = create_resp.json()["id"]
    ack_resp = await client.patch(f"/api/v1/alerts/{alert_id}/ack", json={"acknowledged_by": "ops"})
    assert ack_resp.status_code == 200
    assert ack_resp.json()["status"] == "acknowledged"
    assert ack_resp.json()["acknowledged_by"] == "ops"


@pytest.mark.asyncio
async def test_resolve_alert(client: AsyncClient):
    """PATCH /resolve should transition alert to resolved status."""
    create_resp = await client.post("/api/v1/alerts", json={"title": "Resolve Me", "severity": "critical"})
    alert_id = create_resp.json()["id"]
    res_resp = await client.patch(f"/api/v1/alerts/{alert_id}/resolve", json={
        "resolved_by": "ops",
        "resolution_note": "Service restarted successfully.",
    })
    assert res_resp.status_code == 200
    assert res_resp.json()["status"] == "resolved"


@pytest.mark.asyncio
async def test_invalid_status_filter_returns_422(client: AsyncClient):
    """Invalid status query param should return 422."""
    resp = await client.get("/api/v1/alerts?status=unknown_status")
    assert resp.status_code == 422
