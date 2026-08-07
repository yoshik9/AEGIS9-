"""
Decision Support Schemas
========================
Pydantic request/response models for the decision engine APIs.

Endpoints:
  POST /api/v1/decision/health-score    — compute health score from telemetry
  GET  /api/v1/decision/recommendations — list rule-based remediation steps
  GET  /api/v1/decision/correlations    — metric correlation matrix
  GET  /api/v1/decision/severity        — severity classification of metrics
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── Request Schemas ────────────────────────────────────────────────────────────

class HealthScoreRequest(BaseModel):
    """
    Input metrics for health score computation.
    """
    hostname: str = Field(default="unknown-host", description="Target host identifier")
    cpu_percent: float = Field(..., ge=0.0, le=100.0, description="Current CPU utilization %")
    memory_percent: float = Field(..., ge=0.0, le=100.0, description="Current memory utilization %")
    disk_percent: float = Field(..., ge=0.0, le=100.0, description="Current disk utilization %")
    anomaly_score: Optional[float] = Field(
        None, ge=0.0, le=1.0,
        description="ML model anomaly probability score (0.0–1.0). If provided, incorporated into composite."
    )
    active_anomalies: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of active anomaly records from the ML engine",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "hostname": "node-01",
                    "cpu_percent": 72.3,
                    "memory_percent": 85.0,
                    "disk_percent": 40.0,
                    "anomaly_score": 0.65,
                    "active_anomalies": [
                        {"metric_name": "memory_percent", "anomaly_score": 0.75}
                    ],
                }
            ]
        }
    }


class CorrelationRequest(BaseModel):
    """
    Input for computing Pearson correlation between two metric time series.
    """
    hostname: str = Field(default="unknown-host")
    metric_a_name: str = Field(..., description="Name of first metric (e.g. 'cpu_percent')")
    metric_b_name: str = Field(..., description="Name of second metric (e.g. 'memory_percent')")
    metric_a_values: List[float] = Field(..., min_length=2, description="Historical time series values for metric A")
    metric_b_values: List[float] = Field(..., min_length=2, description="Historical time series values for metric B")


# ── Response Schemas ───────────────────────────────────────────────────────────

class SeverityLevel(BaseModel):
    """Severity classification for a single metric."""
    metric_name: str
    value: float
    anomaly_score: float
    severity: str = Field(..., description="low | medium | high | critical")
    description: str


class RecommendationItem(BaseModel):
    """A single actionable remediation step."""
    action: str = Field(..., description="Machine-readable action code (e.g. THROTTLE_WORKLOAD)")
    priority: str = Field(..., description="Priority: LOW | MEDIUM | HIGH | CRITICAL")
    description: str = Field(..., description="Human-readable remediation instruction")
    target_metric: Optional[str] = Field(None, description="Metric this recommendation addresses")


class HealthScoreResponse(BaseModel):
    """
    Result of the Decision Support Engine health assessment.
    """
    hostname: str
    health_score: float = Field(
        ..., ge=0.0, le=100.0,
        description="Composite health score: 0.0=Critical, 100.0=Perfect"
    )
    health_label: str = Field(
        ..., description="Human-readable label: Healthy | Degraded | Critical"
    )
    overall_severity: str = Field(..., description="low | medium | high | critical")
    severity_breakdown: List[SeverityLevel] = Field(
        default_factory=list, description="Per-metric severity classifications"
    )
    recommendations: List[RecommendationItem] = Field(
        default_factory=list, description="Ordered list of recommended remediation actions"
    )
    anomaly_adjusted: bool = Field(
        default=False, description="True if ML anomaly score was factored into health score"
    )
    evaluated_anomalies_count: int = Field(default=0)
    timestamp: str = Field(..., description="UTC ISO-8601 timestamp")


class CorrelationResponse(BaseModel):
    """Result of the metric correlation computation."""
    hostname: str
    metric_a_name: str
    metric_b_name: str
    pearson_coefficient: float = Field(
        ..., ge=-1.0, le=1.0,
        description="Pearson correlation coefficient: 1.0=Strong Positive, -1.0=Strong Negative, 0=No Correlation"
    )
    correlation_label: str = Field(
        ...,
        description="Human-readable label: Strong Positive | Moderate Positive | Weak | Moderate Negative | Strong Negative"
    )
    interpretation: str = Field(
        ..., description="Plain-language explanation of the correlation finding"
    )
    samples_used: int = Field(..., description="Number of data points in each vector")
    timestamp: str = Field(..., description="UTC ISO-8601 timestamp")
