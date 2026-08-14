"""
AEGIS End-to-End Pipeline Integration Test
============================================
Verifies the complete AEGIS telemetry processing pipeline for both MSL and SMAP missions:
  Telemetry Ingestion → Feature Matrix → ML Inference (RandomForest) →
  Decision Support Engine → Severity Classification → Alert Service →
  Operational Intelligence → Output Payload
"""

import pytest
import numpy as np
from ml.inference.service import MLInferenceService, PredictionResult
from app.services.decision_service import DecisionService
from app.services.alert_service import AlertService
from app.schemas.decision import HealthScoreRequest
from app.schemas.prediction import TelemetryPredictRequest


@pytest.fixture(scope="module")
def ml_service():
    return MLInferenceService.get_instance()


@pytest.fixture(scope="module")
def decision_service():
    return DecisionService()


@pytest.fixture(scope="module")
def alert_service():
    return AlertService()


# ── MSL Pipeline Flow Test ───────────────────────────────────────────────────

def test_msl_mission_end_to_end_pipeline(ml_service, decision_service, alert_service):
    """
    Simulates a full telemetry snapshot from the MSL (Curiosity Rover) mission.
    """
    msl_telemetry = {
        "hostname": "msl-rover-01",
        "mission": "MSL",
        "cpu": {"percent": 88.5, "per_core": [85.0, 92.0], "load_avg_1m": 3.8},
        "memory": {"percent": 82.4, "total_bytes": 16000000000, "used_bytes": 13184000000},
        "disk": {"percent": 60.0, "read_bytes": 102400, "write_bytes": 51200},
        "network": {"bytes_sent": 204800, "bytes_recv": 409600, "errors_in": 2},
        "processes": {"total": 140, "running": 5, "sleeping": 135},
    }

    # 1. ML Inference
    result: PredictionResult = ml_service.predict(msl_telemetry)
    assert result.prediction in (0, 1)
    assert 0.0 <= result.anomaly_score <= 1.0
    assert 0.0 <= result.confidence <= 1.0
    assert result.severity in ("low", "medium", "high", "critical")
    assert result.inference_time_ms > 0.0
    assert result.model_metadata["model_name"] == "RandomForest"

    # 2. Decision Support Engine — Composite Health Score
    health_req = HealthScoreRequest(
        hostname=msl_telemetry["hostname"],
        cpu_percent=msl_telemetry["cpu"]["percent"],
        memory_percent=msl_telemetry["memory"]["percent"],
        disk_percent=msl_telemetry["disk"]["percent"],
        anomaly_score=result.anomaly_score,
    )
    health_resp = decision_service.compute_health_score(health_req)

    assert health_resp.hostname == "msl-rover-01"
    assert 0.0 <= health_resp.health_score <= 100.0
    assert health_resp.health_label in ("Healthy", "Degraded", "Critical", "Down")
    assert health_resp.overall_severity in ("low", "medium", "high", "critical")
    assert len(health_resp.severity_breakdown) == 3

    # 3. Alert Generation
    initial_count = alert_service.active_alert_count
    if result.anomaly_score >= 0.5:
        alert = alert_service.generate_alert_from_prediction(
            hostname=msl_telemetry["hostname"],
            anomaly_score=result.anomaly_score,
            severity=result.severity,
            extra={"mission": "MSL", "prediction": result.prediction},
        )
        assert alert is not None
        assert alert_service.active_alert_count == initial_count + 1
        assert alert.severity == result.severity

    # 4. Recommendations
    recs = decision_service.get_recommendations_for_severity("cpu_percent", result.severity)
    assert isinstance(recs, list)


# ── SMAP Pipeline Flow Test ──────────────────────────────────────────────────

def test_smap_mission_end_to_end_pipeline(ml_service, decision_service, alert_service):
    """
    Simulates a full telemetry snapshot from the SMAP (Satellite) mission.
    """
    smap_telemetry = {
        "hostname": "smap-sat-02",
        "mission": "SMAP",
        "cpu": {"percent": 35.0, "per_core": [30.0, 40.0], "load_avg_1m": 0.8},
        "memory": {"percent": 42.0, "total_bytes": 32000000000, "used_bytes": 13440000000},
        "disk": {"percent": 30.0, "read_bytes": 50000, "write_bytes": 20000},
        "network": {"bytes_sent": 100000, "bytes_recv": 200000, "errors_in": 0},
        "processes": {"total": 80, "running": 2, "sleeping": 78},
    }

    # 1. ML Inference
    result: PredictionResult = ml_service.predict(smap_telemetry)
    assert result.prediction in (0, 1)
    assert 0.0 <= result.anomaly_score <= 1.0
    assert 0.0 <= result.confidence <= 1.0
    assert result.severity in ("low", "medium", "high", "critical")
    assert result.model_metadata["model_name"] == "RandomForest"

    # 2. Decision Support Engine — Health Assessment
    health_req = HealthScoreRequest(
        hostname=smap_telemetry["hostname"],
        cpu_percent=smap_telemetry["cpu"]["percent"],
        memory_percent=smap_telemetry["memory"]["percent"],
        disk_percent=smap_telemetry["disk"]["percent"],
        anomaly_score=result.anomaly_score,
    )
    health_resp = decision_service.compute_health_score(health_req)
    assert 0.0 <= health_resp.health_score <= 100.0

    # 3. Numeric feature vector input (direct array preprocessing)
    feature_vector = np.random.randn(375).astype(np.float32)
    vector_result = ml_service.predict(feature_vector)
    assert vector_result.prediction in (0, 1)
    assert 0.0 <= vector_result.anomaly_score <= 1.0
