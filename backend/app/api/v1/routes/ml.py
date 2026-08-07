"""
ML Route — Prediction & System Status
---------------------------------------
Implements the ML inference endpoints for AEGIS.

Endpoints:
  POST /api/v1/ml/predict        — run anomaly inference on telemetry input
  GET  /api/v1/ml/system-status  — ML model and platform status snapshot

Architecture:
  Routes are intentionally thin. All logic lives in AnomalyDetector and
  MLInferenceService (ml/inference/service.py).
"""

import time
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.exceptions import MLModelNotReadyError
from app.ml.detector import AnomalyDetector
from app.schemas.alert import AlertCreateRequest
from app.schemas.prediction import (
    ModelMetadata,
    PredictionResponse,
    SystemStatusResponse,
    TelemetryPredictRequest,
)
from app.services.alert_service import AlertService, get_alert_service

router = APIRouter(prefix="/ml", tags=["Machine Learning"])

# ── Singleton detector (loads model once at import time) ─────────────────────
_detector = AnomalyDetector()
_startup_time = time.time()
_prediction_counter = 0
_last_prediction_ts: Optional[str] = None


# ── Prediction Endpoint ───────────────────────────────────────────────────────

@router.post(
    "/predict",
    response_model=PredictionResponse,
    summary="Run anomaly inference on telemetry input",
    description=(
        "Accepts a telemetry snapshot (as a structured dict or flat feature vector) "
        "and returns an ML-based anomaly prediction with score, severity, confidence, "
        "and model metadata. Automatically raises an alert if anomaly score exceeds threshold."
    ),
    status_code=status.HTTP_200_OK,
)
async def predict(
    payload: TelemetryPredictRequest,
    alert_service: AlertService = Depends(get_alert_service),
) -> PredictionResponse:
    """
    POST /api/v1/ml/predict

    Example request body:
    ```json
    {
      "hostname": "node-01",
      "telemetry": {
        "cpu": {"percent": 88.5},
        "memory": {"percent": 92.1},
        "disk": {"percent": 40.0}
      }
    }
    ```
    """
    global _prediction_counter, _last_prediction_ts

    if not _detector.is_ready:
        raise MLModelNotReadyError()

    try:
        result = _detector.predict(payload.telemetry)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INFERENCE_ERROR", "message": str(exc)},
        ) from exc

    _prediction_counter += 1
    _last_prediction_ts = result.timestamp

    # Auto-generate alert when prediction is anomalous above threshold
    alert_service.generate_alert_from_prediction(
        hostname=payload.hostname,
        anomaly_score=result.anomaly_score,
        severity=result.severity,
        extra={"prediction": result.prediction, "confidence": result.confidence},
    )

    return PredictionResponse(
        hostname=payload.hostname,
        prediction=result.prediction,
        is_anomaly=result.is_anomaly,
        anomaly_score=result.anomaly_score,
        confidence=result.confidence,
        severity=result.severity,
        model_metadata=ModelMetadata(**result.model_metadata),
        inference_time_ms=result.inference_time_ms,
        timestamp=result.timestamp,
    )


# ── System Status Endpoint ────────────────────────────────────────────────────

@router.get(
    "/system-status",
    response_model=SystemStatusResponse,
    summary="ML model and platform status snapshot",
    description=(
        "Returns the current ML model loading status, active alert count, "
        "cumulative prediction count, and service uptime."
    ),
)
async def system_status(
    alert_service: AlertService = Depends(get_alert_service),
) -> SystemStatusResponse:
    """
    GET /api/v1/ml/system-status

    Provides a quick diagnostic view of the ML platform health.
    """
    model_info = _detector.model_info
    uptime = round(time.time() - _startup_time, 1)

    return SystemStatusResponse(
        platform_status="ok" if _detector.is_ready else "degraded",
        model_status=model_info.get("status", "UNLOADED"),
        model_name=model_info.get("model_name"),
        model_mission=model_info.get("mission"),
        model_f1_score=model_info.get("f1_score"),
        model_roc_auc=model_info.get("roc_auc"),
        active_alerts=alert_service.active_alert_count,
        total_predictions_served=_prediction_counter,
        last_prediction_timestamp=_last_prediction_ts,
        uptime_seconds=uptime,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
