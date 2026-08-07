"""
Decision Support Service
========================
Application service layer that orchestrates the decision/ module components
(HealthScoreEngine, SeverityClassifier, ActionRecommender, CorrelationAnalyzer)
and exposes clean FastAPI-compatible methods.

This service is stateless and functions as a pure computation layer.
"""

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Allow importing the top-level `decision` package regardless of working directory
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from decision.health_score import HealthScoreEngine
from decision.severity import SeverityClassifier
from decision.recommender import ActionRecommender
from decision.correlation import CorrelationAnalyzer
from decision.decision_engine import DecisionSupportEngine

from app.schemas.decision import (
    HealthScoreRequest,
    HealthScoreResponse,
    CorrelationRequest,
    CorrelationResponse,
    RecommendationItem,
    SeverityLevel,
)

logger = logging.getLogger("AEGIS_DecisionService")


# ── Health label helper ────────────────────────────────────────────────────────

def _health_label(score: float) -> str:
    """Map numeric health score to a human-readable label."""
    if score >= 75.0:
        return "Healthy"
    elif score >= 50.0:
        return "Degraded"
    elif score >= 25.0:
        return "Critical"
    return "Down"


def _correlation_label(coeff: float) -> str:
    """Convert Pearson coefficient to a descriptive label."""
    abs_c = abs(coeff)
    direction = "Positive" if coeff >= 0 else "Negative"
    if abs_c >= 0.8:
        return f"Strong {direction}"
    elif abs_c >= 0.5:
        return f"Moderate {direction}"
    elif abs_c >= 0.2:
        return f"Weak {direction}"
    return "No Correlation"


def _correlation_interpretation(metric_a: str, metric_b: str, coeff: float) -> str:
    """Generate a plain-English interpretation of the correlation."""
    label = _correlation_label(coeff)
    if abs(coeff) < 0.2:
        return f"{metric_a} and {metric_b} show no meaningful statistical correlation (r={coeff:.3f})."
    direction_desc = "tend to increase together" if coeff > 0 else "tend to move in opposite directions"
    return (
        f"{label} correlation detected (r={coeff:.3f}): "
        f"{metric_a} and {metric_b} {direction_desc}. "
        f"This may indicate a causal or shared-load relationship."
    )


# ── MONITORED METRICS ──────────────────────────────────────────────────────────

_MONITORED_METRICS = [
    ("cpu_percent", "CPU utilization too high"),
    ("memory_percent", "Memory utilization too high"),
    ("disk_percent", "Disk utilization too high"),
]


class DecisionService:
    """
    Stateless application service orchestrating the AEGIS Decision Support Engine.

    Wraps the low-level decision module classes and translates their outputs
    into structured Pydantic-compatible response objects.
    """

    def __init__(self) -> None:
        self._health_engine = HealthScoreEngine()
        self._severity = SeverityClassifier()
        self._recommender = ActionRecommender()
        self._correlation = CorrelationAnalyzer()
        self._engine = DecisionSupportEngine()
        logger.info("DecisionService initialized with all sub-engines.")

    def compute_health_score(self, request: HealthScoreRequest) -> HealthScoreResponse:
        """
        Orchestrates full health assessment for a node:
          1. Computes base weighted metric health score.
          2. Adjusts score downward if ML anomaly score indicates anomaly.
          3. Classifies severity per metric.
          4. Generates rule-based recommendations.
          5. Runs DecisionSupportEngine to incorporate active anomalies.
        """
        metrics = {
            "cpu_percent": request.cpu_percent,
            "memory_percent": request.memory_percent,
            "disk_percent": request.disk_percent,
        }

        # Base health score from metric utilization
        base_score: float = self._health_engine.compute_composite_score(metrics)

        # Adjust health score with ML anomaly signal (anomaly reduces health score)
        anomaly_adjusted = False
        if request.anomaly_score is not None:
            # Penalise up to 25 points when anomaly score approaches 1.0
            penalty = request.anomaly_score * 25.0
            base_score = max(0.0, base_score - penalty)
            anomaly_adjusted = True

        health_score = round(base_score, 2)

        # Per-metric severity classification
        severity_breakdown: List[SeverityLevel] = []
        for metric_name, description in _MONITORED_METRICS:
            val = metrics.get(metric_name, 0.0)
            # Use anomaly_score for ML-aware threshold, else proportional
            ml_score = request.anomaly_score if request.anomaly_score is not None else (val / 100.0)
            sev = self._severity.classify(metric_name, val, ml_score)
            severity_breakdown.append(
                SeverityLevel(
                    metric_name=metric_name,
                    value=val,
                    anomaly_score=round(ml_score, 4),
                    severity=sev,
                    description=description,
                )
            )

        # Run decision engine to get overall severity and recommendations
        engine_result = self._engine.evaluate_node_state(metrics, request.active_anomalies)
        overall_severity: str = engine_result.get("overall_severity", "low")
        raw_recommendations: List[Dict[str, Any]] = engine_result.get("remediation_actions", [])

        # Also supplement recommendations from per-metric classification
        for sl in severity_breakdown:
            if sl.severity in ("high", "critical"):
                extra_recs = self._recommender.recommend_actions(sl.metric_name, sl.severity)
                for rec in extra_recs:
                    if not any(r.get("action") == rec.get("action") for r in raw_recommendations):
                        raw_recommendations.append(rec)

        # Convert to Pydantic RecommendationItem list (deduplicated)
        seen_actions = set()
        recommendations: List[RecommendationItem] = []
        for rec in raw_recommendations:
            action_code = rec.get("action", "")
            if action_code not in seen_actions:
                seen_actions.add(action_code)
                recommendations.append(
                    RecommendationItem(
                        action=action_code,
                        priority=rec.get("priority", "LOW"),
                        description=rec.get("description", ""),
                        target_metric=rec.get("target_metric"),
                    )
                )

        return HealthScoreResponse(
            hostname=request.hostname,
            health_score=health_score,
            health_label=_health_label(health_score),
            overall_severity=overall_severity,
            severity_breakdown=severity_breakdown,
            recommendations=recommendations,
            anomaly_adjusted=anomaly_adjusted,
            evaluated_anomalies_count=len(request.active_anomalies),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def compute_correlation(self, request: CorrelationRequest) -> CorrelationResponse:
        """
        Calculates Pearson correlation between two metric time series.
        """
        coeff = self._correlation.calculate_pearson_correlation(
            request.metric_a_values, request.metric_b_values
        )
        coeff = round(coeff, 4)

        return CorrelationResponse(
            hostname=request.hostname,
            metric_a_name=request.metric_a_name,
            metric_b_name=request.metric_b_name,
            pearson_coefficient=coeff,
            correlation_label=_correlation_label(coeff),
            interpretation=_correlation_interpretation(
                request.metric_a_name, request.metric_b_name, coeff
            ),
            samples_used=len(request.metric_a_values),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def get_recommendations_for_severity(
        self, metric_name: str, severity: str
    ) -> List[RecommendationItem]:
        """
        Returns a list of rule-based recommendations for a given metric and severity.
        """
        raw = self._recommender.recommend_actions(metric_name, severity)
        return [
            RecommendationItem(
                action=rec.get("action", "MONITOR"),
                priority=rec.get("priority", "LOW"),
                description=rec.get("description", ""),
                target_metric=metric_name,
            )
            for rec in raw
        ]


# ── Module-level singleton ─────────────────────────────────────────────────────
_decision_service: Optional[DecisionService] = None


def get_decision_service() -> DecisionService:
    """
    Returns the module-level singleton DecisionService instance.
    Safe to call from FastAPI Depends() without a DB session.
    """
    global _decision_service
    if _decision_service is None:
        _decision_service = DecisionService()
    return _decision_service
