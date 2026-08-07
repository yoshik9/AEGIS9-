"""
Action Recommender Engine
=========================
Analyzes active anomalies and suggests corrective administrative operations
(e.g. restart service, flush cache, throttle workloads).
"""

from typing import List, Dict, Any

class ActionRecommender:
    """
    Recommends corrective tasks depending on the severity and class of system anomalies.
    """
    def __init__(self):
        pass

    def recommend_actions(self, anomaly_type: str, severity: str) -> List[Dict[str, Any]]:
        """
        Determines appropriate operations recommendations given type and severity.
        """
        recommendations = []
        if anomaly_type == "cpu_percent" and severity in ["high", "critical"]:
            recommendations.append({
                "action": "THROTTLE_WORKLOAD",
                "priority": "HIGH",
                "description": "Identify high-CPU processes using top/ps and apply CPU limits or process nice values."
            })
            recommendations.append({
                "action": "SCALE_COMPUTE",
                "priority": "MEDIUM",
                "description": "Increase CPU allocation or scale up replicas if load remains elevated."
            })
        elif anomaly_type == "memory_percent" and severity in ["high", "critical"]:
            recommendations.append({
                "action": "FLUSH_CACHES",
                "priority": "HIGH",
                "description": "Trigger local application memory reclaim or clear volatile system buffers."
            })
            recommendations.append({
                "action": "KILL_LEAKY_PROCESS",
                "priority": "HIGH",
                "description": "Find process with continuously climbing RSS memory footprint and restart it."
            })
        else:
            recommendations.append({
                "action": "MONITOR_TRENDS",
                "priority": "LOW",
                "description": "Observe telemetry graphs for continuous growth patterns."
            })
        
        return recommendations
