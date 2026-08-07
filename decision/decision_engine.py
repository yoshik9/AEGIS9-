"""
Decision Support Engine
=======================
The main coordinator of the decision module. It ingests active metrics and anomalies,
computes the node health score, evaluates severity, and builds a list of remediation steps.
"""

from typing import Dict, Any, List
from decision.health_score import HealthScoreEngine
from decision.severity import SeverityClassifier
from decision.recommender import ActionRecommender

class DecisionSupportEngine:
    """
    Coordinates metrics analysis to recommend corrective operations.
    """
    def __init__(self):
        self.health_engine = HealthScoreEngine()
        self.severity_classifier = SeverityClassifier()
        self.recommender = ActionRecommender()

    def evaluate_node_state(self, metrics: Dict[str, float], active_anomalies: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Runs the complete decision engine sequence on a node.
        """
        health_score = self.health_engine.compute_composite_score(metrics)
        
        recommendations = []
        incident_severities = []
        
        for anomaly in active_anomalies:
            metric_name = anomaly.get("metric_name", "")
            val = metrics.get(metric_name, 0.0)
            score = anomaly.get("anomaly_score", 0.0)
            
            sev = self.severity_classifier.classify(metric_name, val, score)
            incident_severities.append(sev)
            
            recs = self.recommender.recommend_actions(metric_name, sev)
            recommendations.extend(recs)
            
        overall_severity = "low"
        if "critical" in incident_severities:
            overall_severity = "critical"
        elif "high" in incident_severities:
            overall_severity = "high"
        elif "medium" in incident_severities:
            overall_severity = "medium"

        return {
            "health_score": health_score,
            "overall_severity": overall_severity,
            "remediation_actions": recommendations,
            "evaluated_anomalies_count": len(active_anomalies)
        }
