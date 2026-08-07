"""
Severity Classifier
===================
Categorizes detected anomalies into operational severities (Low, Medium, High, Critical)
based on multi-dimensional thresholds and duration metrics.
"""

from typing import Dict, Any

class SeverityClassifier:
    """
    Classifies anomalous incidents dynamically.
    """
    def __init__(self):
        pass

    def classify(self, metric_name: str, value: float, anomaly_score: float) -> str:
        """
        Determines the priority or severity of the trigger based on value and ML prediction confidence.
        """
        if anomaly_score >= 0.9 or (metric_name in ["cpu_percent", "memory_percent"] and value >= 95.0):
            return "critical"
        elif anomaly_score >= 0.75 or value >= 85.0:
            return "high"
        elif anomaly_score >= 0.5:
            return "medium"
        return "low"
