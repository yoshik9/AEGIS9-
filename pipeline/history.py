"""
Prediction History Store
========================
In-memory and JSON-persisted repository for storing telemetry inference results.
Tracks all 8 required fields: timestamp, Telemetry ID, Prediction, Confidence,
Health Score, Severity, Generated Alert, Recommendation.
"""

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional
import pandas as pd


@dataclass
class PredictionRecord:
    """
    Schema for a stored prediction history entry.
    Contains all required AEGIS output fields.
    """
    timestamp: str
    telemetry_id: str
    prediction: int  # 0 for Normal, 1 for Anomaly
    confidence: float  # [0.0 - 1.0]
    health_score: float  # [0.0 - 100.0]
    severity: str  # "low", "medium", "high", "critical"
    generated_alert: Optional[Dict[str, Any]]
    recommendation: List[Dict[str, Any]]
    
    # Additional traceability fields
    mission: str = "SMAP"
    record_index: int = 0
    anomaly_score: float = 0.0
    true_label: int = 0
    inference_time_ms: float = 0.0
    operational_summary: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PredictionHistoryStore:
    """
    Thread-safe repository for persisting and querying prediction history records.
    """

    def __init__(self, persistence_file: Optional[Path | str] = None) -> None:
        self._records: List[PredictionRecord] = []
        self._lock = Lock()
        
        if persistence_file:
            self.persistence_file = Path(persistence_file)
        else:
            base_dir = Path(__file__).resolve().parents[1]
            self.persistence_file = base_dir / "reports" / "prediction_history.json"

    def append(self, record: PredictionRecord) -> None:
        """Appends a new prediction record thread-safely."""
        with self._lock:
            self._records.append(record)

    def get_all(self) -> List[PredictionRecord]:
        """Returns copies of all records."""
        with self._lock:
            return list(self._records)

    def count(self) -> int:
        with self._lock:
            return len(self._records)

    def to_dataframe(self) -> pd.DataFrame:
        """Converts history records into a pandas DataFrame."""
        with self._lock:
            data = [r.to_dict() for r in self._records]
        if not data:
            return pd.DataFrame()
        return pd.DataFrame(data)

    def save_json(self, destination: Optional[Path | str] = None) -> Path:
        """
        Saves all history records as formatted JSON.

        Args:
            destination: Path to save JSON file. Defaults to self.persistence_file.

        Returns:
            Path of saved JSON file.
        """
        target_path = Path(destination) if destination else self.persistence_file
        target_path.parent.mkdir(parents=True, exist_ok=True)

        with self._lock:
            data = [r.to_dict() for r in self._records]

        with open(target_path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)

        return target_path

    def summary(self) -> Dict[str, Any]:
        """
        Generates aggregate metrics summary over all stored records.
        """
        with self._lock:
            records = list(self._records)

        if not records:
            return {
                "total_records": 0,
                "anomalies_detected": 0,
                "anomaly_rate_pct": 0.0,
                "avg_health_score": 100.0,
                "avg_confidence": 0.0,
                "avg_inference_time_ms": 0.0,
                "alerts_generated": 0,
                "severity_counts": {},
            }

        total = len(records)
        anomalies = sum(1 for r in records if r.prediction == 1)
        alerts = sum(1 for r in records if r.generated_alert is not None)
        
        avg_health = float(sum(r.health_score for r in records) / total)
        avg_conf = float(sum(r.confidence for r in records) / total)
        avg_inf_time = float(sum(r.inference_time_ms for r in records) / total)

        severity_counts: Dict[str, int] = {}
        for r in records:
            severity_counts[r.severity] = severity_counts.get(r.severity, 0) + 1

        # Accuracy vs ground truth labels if present
        correct_predictions = sum(1 for r in records if r.prediction == r.true_label)
        accuracy = round(float(correct_predictions / total) * 100, 2)

        return {
            "total_records": total,
            "anomalies_detected": anomalies,
            "anomaly_rate_pct": round((anomalies / total) * 100, 2),
            "alerts_generated": alerts,
            "accuracy_pct": accuracy,
            "avg_health_score": round(avg_health, 2),
            "avg_confidence": round(avg_conf, 4),
            "avg_inference_time_ms": round(avg_inf_time, 3),
            "severity_counts": severity_counts,
        }
