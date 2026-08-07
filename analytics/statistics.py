"""
Statistics Analytics
====================
Calculates statistical summaries and descriptors (min, max, mean, variance, percentiles)
on historical system metric streams.
"""

from typing import List, Dict, Any

class DescriptiveStatistics:
    """
    Computes statistical properties for system telemetry data series.
    """
    def __init__(self):
        pass

    def compute_summary(self, data_points: List[float]) -> Dict[str, float]:
        """
        Computes standard statistics: mean, min, max, std_dev, median, p95, p99.
        """
        if not data_points:
            return {}
        
        sorted_points = sorted(data_points)
        n = len(sorted_points)
        mean_val = sum(sorted_points) / n
        
        # Calculate standard deviation
        variance = sum((x - mean_val) ** 2 for x in sorted_points) / n
        std_dev = variance ** 0.5
        
        def percentile(p: float) -> float:
            k = (n - 1) * p
            f = int(k)
            c = f + 1
            if c < n:
                return sorted_points[f] + (sorted_points[c] - sorted_points[f]) * (k - f)
            return sorted_points[f]

        return {
            "min": sorted_points[0],
            "max": sorted_points[-1],
            "mean": mean_val,
            "std_dev": std_dev,
            "median": percentile(0.5),
            "p95": percentile(0.95),
            "p99": percentile(0.99)
        }
