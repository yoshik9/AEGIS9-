"""
Anomaly Detector — Application Layer Bridge
--------------------------------------------
This module bridges the FastAPI application layer with the ML Inference Service
(ml/inference/service.py). It adapts TelemetryPayload inputs to the inference
service's format and returns structured prediction results.

It replaces the original stub with a working implementation, without modifying
any of the upstream ML training or evaluation modules.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Union

# Ensure project root is on sys.path so `ml.inference` is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from ml.inference.service import MLInferenceService, PredictionResult
from app.schemas.telemetry import TelemetryPayload

logger = logging.getLogger("AEGIS_AnomalyDetector")


def _payload_to_dict(payload: Union[TelemetryPayload, Dict[str, Any]]) -> Dict[str, Any]:
    """
    Converts a TelemetryPayload (or existing dict) into a nested dict suitable
    for the MLInferenceService feature extractor.
    """
    if isinstance(payload, TelemetryPayload):
        return payload.model_dump()
    return payload


class AnomalyDetector:
    """
    Application-layer anomaly detector powered by the MLInferenceService.

    Accepts TelemetryPayload snapshots, extracts telemetry metrics, delegates
    to MLInferenceService.predict(), and returns structured PredictionResult objects.

    Usage:
        detector = AnomalyDetector()
        result = detector.predict(payload)
    """

    def __init__(self, saved_models_dir: Optional[Path] = None) -> None:
        """
        Initialises the detector by loading the best saved model via MLInferenceService.
        Model loading is lazy and thread-safe at the singleton level.
        """
        self._service: MLInferenceService = MLInferenceService.get_instance()
        logger.info(
            "AnomalyDetector initialized. Model loaded: %s | Status: %s",
            self._service.metadata.get("model_name", "unknown"),
            "LOADED" if self._service.is_loaded else "FALLBACK",
        )

    # ── Public API ─────────────────────────────────────────────────────────────

    def predict(
        self, payload: Union[TelemetryPayload, Dict[str, Any]]
    ) -> PredictionResult:
        """
        Runs anomaly inference on a telemetry snapshot.

        Args:
            payload: Either a TelemetryPayload Pydantic model or a raw dict.

        Returns:
            PredictionResult with prediction, anomaly_score, severity,
            model_metadata, and inference timing.
        """
        telemetry_dict = _payload_to_dict(payload)
        result = self._service.predict(telemetry_dict)

        logger.debug(
            "Prediction | is_anomaly=%s anomaly_score=%.4f severity=%s inference=%.2fms",
            result.is_anomaly,
            result.anomaly_score,
            result.severity,
            result.inference_time_ms,
        )
        return result

    def predict_score(
        self, payload: Union[TelemetryPayload, Dict[str, Any]]
    ) -> float:
        """
        Convenience method — returns only the anomaly_score float [0.0, 1.0].
        Backward-compatible with the original stub interface.
        """
        return self.predict(payload).anomaly_score

    # ── Metadata ──────────────────────────────────────────────────────────────

    @property
    def is_ready(self) -> bool:
        """True if the ML model is loaded and ready for inference."""
        return self._service.is_loaded

    @property
    def model_info(self) -> Dict[str, Any]:
        """Returns metadata dict for the loaded model."""
        return {
            "model_name": self._service.metadata.get("model_name", "Unknown"),
            "mission": self._service.metadata.get("mission", "SMAP"),
            "f1_score": self._service.metadata.get("f1_score"),
            "roc_auc": self._service.metadata.get("roc_auc"),
            "expected_features": self._service.expected_features_count,
            "status": "LOADED" if self._service.is_loaded else "FALLBACK",
        }
