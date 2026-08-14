"""
Reports Route
--------------
Serves pre-generated static report files to the AEGIS frontend dashboard.

Endpoints:
  GET /api/v1/reports/prediction-history  — full prediction history from pipeline run
  GET /api/v1/reports/model-comparison    — model comparison summary (all 6 models)
  GET /api/v1/reports/best-model          — selected best model metadata
  GET /api/v1/reports/files               — list of available static report files

Architecture:
  These endpoints read pre-generated JSON files produced by the ML evaluation
  pipeline. They do NOT re-run inference — they serve existing pipeline outputs.
  This keeps the frontend data honest and avoids hardcoding ML results.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/reports", tags=["Reports"])

# ── File paths (relative to project root, two levels above backend/app) ────────
_PROJECT_ROOT = Path(__file__).resolve().parents[5]
_REPORTS_DIR = _PROJECT_ROOT / "reports"
_GENERATED_DIR = _REPORTS_DIR / "generated"
_SAVED_MODELS_DIR = _PROJECT_ROOT / "saved_models"

_PREDICTION_HISTORY_PATH = _REPORTS_DIR / "prediction_history.json"
_MODEL_COMPARISON_PATH = _GENERATED_DIR / "model_comparison_summary.json"
_BEST_MODEL_PATH = _SAVED_MODELS_DIR / "best_model_metadata.json"


def _read_json(path: Path) -> Any:
    """Read and parse a JSON file, raising 503 if not found."""
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "REPORT_NOT_FOUND",
                "message": f"Report file not found: {path.name}. "
                           "Run the ML evaluation pipeline to generate reports.",
            },
        )
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "REPORT_PARSE_ERROR", "message": str(exc)},
        ) from exc


# ── Prediction History ─────────────────────────────────────────────────────────

@router.get(
    "/prediction-history",
    summary="Full prediction history from the ML evaluation pipeline",
    description=(
        "Returns all prediction records generated during the AEGIS evaluation pipeline run. "
        "Each entry contains telemetry_id, mission, prediction, confidence, health_score, "
        "severity, anomaly_score, inference_time_ms, and a full operational_summary."
    ),
)
async def get_prediction_history(
    limit: int = 500,
    mission: str | None = None,
) -> Dict[str, Any]:
    """
    GET /api/v1/reports/prediction-history

    Optional query parameters:
      limit   — maximum number of records to return (default 500, max 750)
      mission — filter by mission label: MSL | SMAP
    """
    data: List[Dict[str, Any]] = _read_json(_PREDICTION_HISTORY_PATH)

    if mission:
        data = [r for r in data if r.get("mission", "").upper() == mission.upper()]

    limit = max(1, min(limit, 750))
    data = data[:limit]

    return {
        "total": len(data),
        "mission_filter": mission,
        "records": data,
    }


# ── Model Comparison ───────────────────────────────────────────────────────────

@router.get(
    "/model-comparison",
    summary="Model comparison summary for all evaluated models",
    description=(
        "Returns the full comparison report generated during ML evaluation, "
        "including rankings, metrics (accuracy, precision, recall, F1, ROC-AUC), "
        "composite scores, and hyperparameters for all 6 model configurations."
    ),
)
async def get_model_comparison() -> Dict[str, Any]:
    """GET /api/v1/reports/model-comparison"""
    return _read_json(_MODEL_COMPARISON_PATH)


# ── Best Model Metadata ────────────────────────────────────────────────────────

@router.get(
    "/best-model",
    summary="Selected best model metadata",
    description=(
        "Returns the metadata of the model selected as best by the evaluation pipeline, "
        "including model name, mission, composite score, accuracy, F1, ROC-AUC, and "
        "selection timestamp."
    ),
)
async def get_best_model() -> Dict[str, Any]:
    """GET /api/v1/reports/best-model"""
    return _read_json(_BEST_MODEL_PATH)


# ── File Listing ───────────────────────────────────────────────────────────────

@router.get(
    "/files",
    summary="List available static report files",
    description="Returns a manifest of all pre-generated report files with size and availability.",
)
async def list_report_files() -> Dict[str, Any]:
    """GET /api/v1/reports/files"""
    report_defs = [
        {
            "id": "prediction-history",
            "name": "Prediction History",
            "description": "Full ML inference results from the evaluation pipeline run",
            "path": str(_PREDICTION_HISTORY_PATH),
            "endpoint": "/api/v1/reports/prediction-history",
            "available": _PREDICTION_HISTORY_PATH.exists(),
            "size_bytes": _PREDICTION_HISTORY_PATH.stat().st_size if _PREDICTION_HISTORY_PATH.exists() else 0,
        },
        {
            "id": "model-comparison",
            "name": "Model Comparison Summary",
            "description": "Ranking and performance metrics for all 6 trained models",
            "path": str(_MODEL_COMPARISON_PATH),
            "endpoint": "/api/v1/reports/model-comparison",
            "available": _MODEL_COMPARISON_PATH.exists(),
            "size_bytes": _MODEL_COMPARISON_PATH.stat().st_size if _MODEL_COMPARISON_PATH.exists() else 0,
        },
        {
            "id": "best-model",
            "name": "Best Model Metadata",
            "description": "Metadata for the selected best-performing model (RandomForest SMAP)",
            "path": str(_BEST_MODEL_PATH),
            "endpoint": "/api/v1/reports/best-model",
            "available": _BEST_MODEL_PATH.exists(),
            "size_bytes": _BEST_MODEL_PATH.stat().st_size if _BEST_MODEL_PATH.exists() else 0,
        },
    ]
    return {
        "total": len(report_defs),
        "files": report_defs,
    }

