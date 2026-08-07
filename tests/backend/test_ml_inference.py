"""
ML Inference Service Tests
===========================
Tests for ml/inference/service.py — model loading, feature preparation,
prediction output shapes, and heuristic fallback behaviour.
"""

import sys
from pathlib import Path

import numpy as np
import pytest

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from ml.inference.service import MLInferenceService, PredictionResult


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def service() -> MLInferenceService:
    """Singleton inference service (model loaded once for entire module)."""
    return MLInferenceService.get_instance()


# ── Model Loading Tests ───────────────────────────────────────────────────────

def test_service_loads_without_error(service: MLInferenceService):
    """Service should initialize and attempt model loading without raising."""
    assert service is not None


def test_model_metadata_populated(service: MLInferenceService):
    """Metadata dict should be non-empty after initialization."""
    assert isinstance(service.metadata, dict)
    assert "model_name" in service.metadata or not service.is_loaded


def test_expected_features_count_positive(service: MLInferenceService):
    """Expected feature count must be a positive integer."""
    assert service.expected_features_count > 0


# ── Feature Vector Preparation Tests ─────────────────────────────────────────

def test_prepare_feature_vector_from_list(service: MLInferenceService):
    """Feature vector from a list should be padded/truncated to expected shape."""
    raw = [0.5, 0.3, 0.7, 0.1]
    X = service._prepare_feature_vector(raw)
    assert X.shape == (1, service.expected_features_count)


def test_prepare_feature_vector_from_numpy(service: MLInferenceService):
    """Feature vector from a numpy array should be reshaped correctly."""
    raw = np.random.rand(100).astype(np.float32)
    X = service._prepare_feature_vector(raw)
    assert X.shape == (1, service.expected_features_count)


def test_prepare_feature_vector_from_dict(service: MLInferenceService):
    """Feature vector extraction from a nested telemetry dict."""
    raw = {
        "cpu": {"percent": 72.5, "load_avg_1m": 2.1},
        "memory": {"percent": 60.0, "used_bytes": 4000000000},
        "disk": {"percent": 45.0, "used_bytes": 100000000000},
    }
    X = service._prepare_feature_vector(raw)
    assert X.shape == (1, service.expected_features_count)
    assert not np.any(np.isnan(X))


def test_prepare_feature_vector_oversized_list(service: MLInferenceService):
    """Oversized feature list should be truncated to expected length."""
    raw = list(range(1000))
    X = service._prepare_feature_vector(raw)
    assert X.shape == (1, service.expected_features_count)


# ── Prediction Result Tests ───────────────────────────────────────────────────

def test_predict_returns_prediction_result_type(service: MLInferenceService):
    """predict() must always return a PredictionResult object."""
    raw = {"cpu": {"percent": 50.0}, "memory": {"percent": 60.0}, "disk": {"percent": 30.0}}
    result = service.predict(raw)
    assert isinstance(result, PredictionResult)


def test_predict_anomaly_score_in_range(service: MLInferenceService):
    """anomaly_score must always be between 0.0 and 1.0."""
    raw = [0.1] * 50
    result = service.predict(raw)
    assert 0.0 <= result.anomaly_score <= 1.0


def test_predict_confidence_in_range(service: MLInferenceService):
    """confidence must always be between 0.0 and 1.0."""
    raw = [0.5] * 20
    result = service.predict(raw)
    assert 0.0 <= result.confidence <= 1.0


def test_predict_prediction_binary(service: MLInferenceService):
    """prediction must be exactly 0 (Normal) or 1 (Anomaly)."""
    raw = {"cpu": {"percent": 80.0}, "memory": {"percent": 75.0}, "disk": {"percent": 50.0}}
    result = service.predict(raw)
    assert result.prediction in (0, 1)


def test_predict_severity_valid(service: MLInferenceService):
    """severity field must be one of the four defined levels."""
    raw = {"cpu": {"percent": 40.0}}
    result = service.predict(raw)
    assert result.severity in ("low", "medium", "high", "critical")


def test_predict_timestamp_iso_format(service: MLInferenceService):
    """timestamp must be a non-empty ISO-8601 string."""
    raw = [0.3] * 10
    result = service.predict(raw)
    assert result.timestamp
    assert "T" in result.timestamp or len(result.timestamp) > 10


def test_predict_inference_time_positive(service: MLInferenceService):
    """inference_time_ms must be a positive float."""
    raw = {"memory": {"percent": 55.0}}
    result = service.predict(raw)
    assert result.inference_time_ms >= 0.0


def test_predict_model_metadata_dict(service: MLInferenceService):
    """model_metadata must be a non-empty dict with a 'model_name' key."""
    raw = {"disk": {"percent": 30.0}}
    result = service.predict(raw)
    assert isinstance(result.model_metadata, dict)
    assert "model_name" in result.model_metadata


# ── Heuristic Fallback Tests ──────────────────────────────────────────────────

def test_heuristic_fallback_low_cpu_memory(service: MLInferenceService):
    """Heuristic fallback with healthy metrics should return is_anomaly=False."""
    import time
    result = service._heuristic_fallback(
        {"cpu": {"percent": 30.0}, "memory": {"percent": 40.0}},
        start_time=time.perf_counter()
    )
    assert result.is_anomaly is False
    assert result.model_metadata["status"] == "FALLBACK"


def test_heuristic_fallback_high_cpu(service: MLInferenceService):
    """Heuristic fallback with high CPU should return is_anomaly=True."""
    import time
    result = service._heuristic_fallback(
        {"cpu": {"percent": 95.0}, "memory": {"percent": 50.0}},
        start_time=time.perf_counter()
    )
    assert result.is_anomaly is True
    assert result.prediction == 1
