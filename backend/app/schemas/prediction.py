"""
Prediction Schemas
==================
Pydantic request/response models for the ML prediction APIs.

Endpoints that use these schemas:
  POST /api/v1/ml/predict      — TelemetryPredictRequest → PredictionResponse
  GET  /api/v1/ml/system-status → SystemStatusResponse
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


# ── Request Schemas ────────────────────────────────────────────────────────────

class TelemetryPredictRequest(BaseModel):
    """
    Telemetry data submitted for anomaly inference.

    Accepts flexible input — either a full TelemetryPayload-compatible dict,
    or a flat list of pre-engineered numeric features.
    """
    hostname: str = Field(
        default="unknown-host",
        description="Originating host/node identifier",
    )
    telemetry: Union[Dict[str, Any], List[float]] = Field(
        ...,
        description=(
            "Telemetry snapshot as a dict (TelemetryPayload-compatible) "
            "or a flat numeric feature vector."
        ),
    )
    timestamp: Optional[datetime] = Field(
        default=None,
        description="UTC timestamp when this reading was collected",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "hostname": "node-01",
                    "telemetry": {
                        "cpu": {"percent": 78.5, "load_avg_1m": 2.1},
                        "memory": {"percent": 82.3, "used_bytes": 5368709120},
                        "disk": {"percent": 45.0, "used_bytes": 214748364800},
                        "network": {"bytes_sent": 102400, "bytes_recv": 512000},
                    },
                }
            ]
        }
    }


# ── Response Schemas ───────────────────────────────────────────────────────────

class ModelMetadata(BaseModel):
    """Metadata about the ML model that produced the prediction."""
    model_name: str = Field(..., description="Name of the trained model (e.g. 'RandomForest')")
    mission: str = Field(..., description="Training dataset mission (e.g. 'SMAP', 'MSL')")
    f1_score: Optional[float] = Field(None, description="Model training F1-Score")
    roc_auc: Optional[float] = Field(None, description="Model training ROC-AUC")
    accuracy: Optional[float] = Field(None, description="Model training Accuracy")
    expected_features: Optional[int] = Field(None, description="Number of features the model expects")
    status: str = Field(default="LOADED", description="Model loading status: LOADED | FALLBACK")


class PredictionResponse(BaseModel):
    """
    Full response returned by POST /api/v1/ml/predict.
    """
    hostname: str = Field(..., description="The node that was analyzed")
    prediction: int = Field(..., description="Raw model prediction: 0=Normal, 1=Anomaly")
    is_anomaly: bool = Field(..., description="True if this reading is classified as anomalous")
    anomaly_score: float = Field(
        ..., ge=0.0, le=1.0, description="Anomaly probability (0.0=Normal, 1.0=Highly Anomalous)"
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Model decision confidence score"
    )
    severity: str = Field(
        ..., description="Derived severity level: low | medium | high | critical"
    )
    model_metadata: ModelMetadata = Field(..., description="Details about the model used for inference")
    inference_time_ms: float = Field(..., description="Wall-clock inference latency in milliseconds")
    timestamp: str = Field(..., description="UTC ISO-8601 timestamp of the prediction")


class SystemStatusResponse(BaseModel):
    """
    Aggregated system and ML platform status for GET /api/v1/ml/system-status.
    """
    platform_status: str = Field(
        ..., description="Overall platform status: ok | degraded | down"
    )
    model_status: str = Field(
        ..., description="ML model loading status: LOADED | FALLBACK | UNLOADED"
    )
    model_name: Optional[str] = Field(None, description="Name of the currently loaded model")
    model_mission: Optional[str] = Field(None, description="Training mission of the loaded model")
    model_f1_score: Optional[float] = Field(None)
    model_roc_auc: Optional[float] = Field(None)
    health_score: Optional[float] = Field(
        None, ge=0.0, le=100.0, description="Last computed composite health score"
    )
    active_alerts: int = Field(default=0, description="Count of currently open alerts")
    total_predictions_served: int = Field(default=0, description="Cumulative inference count since startup")
    last_prediction_timestamp: Optional[str] = Field(
        None, description="ISO-8601 timestamp of the most recent prediction"
    )
    uptime_seconds: Optional[float] = Field(None, description="Service uptime in seconds")
    timestamp: str = Field(..., description="Timestamp of this status snapshot")
