"""
Composite Health Score Engine
=============================
Combines raw telemetry signals and statistical trends into a single, unified health score (0-100)
representing overall node stability.
"""

from typing import Dict

class HealthScoreEngine:
    """
    Formulates a weighted index of device health.
    """
    def __init__(self):
        pass

    def compute_composite_score(self, metrics: Dict[str, float]) -> float:
        """
        Combines CPU, Memory, Disk, and Network statuses into a composite metric (0 to 100).
        """
        # Weighted metric components
        cpu_util = metrics.get("cpu_percent", 0.0)
        mem_util = metrics.get("memory_percent", 0.0)
        disk_util = metrics.get("disk_percent", 0.0)

        # Basic formula: health decreases as resource consumption reaches near capacity
        cpu_score = 100.0 - cpu_util
        mem_score = 100.0 - mem_util
        disk_score = 100.0 - disk_util

        # Weighted aggregate: CPU (40%), Memory (40%), Disk (20%)
        composite = (cpu_score * 0.4) + (mem_score * 0.4) + (disk_score * 0.2)
        return max(0.0, min(100.0, composite))
