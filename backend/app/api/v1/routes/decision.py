"""
Decision Support Route
-----------------------
Implements the Decision Support Engine endpoints for AEGIS.

Endpoints:
  POST /api/v1/decision/health-score   — compute composite health score
  POST /api/v1/decision/correlations   — compute metric correlation
  GET  /api/v1/decision/recommendations — rule-based recommendations for a metric+severity

Architecture:
  All computation is delegated to DecisionService (app/services/decision_service.py),
  which internally uses the decision/ module (HealthScoreEngine, SeverityClassifier,
  ActionRecommender, CorrelationAnalyzer).
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.schemas.decision import (
    CorrelationRequest,
    CorrelationResponse,
    HealthScoreRequest,
    HealthScoreResponse,
    RecommendationItem,
)
from app.services.decision_service import DecisionService, get_decision_service

router = APIRouter(prefix="/decision", tags=["Decision Support"])


# ── Health Score ──────────────────────────────────────────────────────────────

@router.post(
    "/health-score",
    response_model=HealthScoreResponse,
    summary="Compute composite system health score",
    description=(
        "Calculates a 0–100 composite health score from live telemetry metrics. "
        "Optionally incorporates an ML anomaly score for anomaly-adjusted scoring. "
        "Returns severity breakdowns and rule-based recommendations."
    ),
)
async def compute_health_score(
    request: HealthScoreRequest,
    decision_service: DecisionService = Depends(get_decision_service),
) -> HealthScoreResponse:
    """
    POST /api/v1/decision/health-score

    Example:
    ```json
    {
      "hostname": "node-01",
      "cpu_percent": 82.5,
      "memory_percent": 78.2,
      "disk_percent": 45.0,
      "anomaly_score": 0.72
    }
    ```
    """
    return decision_service.compute_health_score(request)


# ── Metric Correlation ────────────────────────────────────────────────────────

@router.post(
    "/correlations",
    response_model=CorrelationResponse,
    summary="Compute Pearson correlation between two metric time series",
    description=(
        "Accepts two equal-length numerical time series vectors and returns the "
        "Pearson correlation coefficient with a plain-language interpretation. "
        "Useful for diagnosing cascade failures (e.g. does CPU saturation cause memory pressure?)."
    ),
)
async def compute_correlation(
    request: CorrelationRequest,
    decision_service: DecisionService = Depends(get_decision_service),
) -> CorrelationResponse:
    """
    POST /api/v1/decision/correlations
    """
    return decision_service.compute_correlation(request)


# ── Recommendations ───────────────────────────────────────────────────────────

@router.get(
    "/recommendations",
    response_model=List[RecommendationItem],
    summary="Get rule-based remediation recommendations",
    description=(
        "Returns deterministic remediation steps for a given metric and severity level. "
        "Useful for populating operator runbooks and automated response workflows."
    ),
)
async def get_recommendations(
    metric_name: str = Query(
        ...,
        description="Metric name to get recommendations for (e.g. 'cpu_percent', 'memory_percent')",
        examples={"cpu": {"value": "cpu_percent"}, "memory": {"value": "memory_percent"}},
    ),
    severity: str = Query(
        ...,
        pattern="^(low|medium|high|critical)$",
        description="Severity level: low | medium | high | critical",
    ),
    decision_service: DecisionService = Depends(get_decision_service),
) -> List[RecommendationItem]:
    """
    GET /api/v1/decision/recommendations?metric_name=cpu_percent&severity=high
    """
    return decision_service.get_recommendations_for_severity(metric_name, severity)
