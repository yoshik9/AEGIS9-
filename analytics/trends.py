"""
Trends Analytics
================
Computes and analyzes trends over time series telemetry data (e.g. moving averages, rates of change).
"""

from typing import List, Dict, Any

class TrendAnalyzer:
    """
    Analyzes historical metrics to detect positive/negative gradients,
    sudden spikes, and compute moving averages.
    """
    def __init__(self):
        pass

    def compute_moving_average(self, data_points: List[float], window_size: int) -> List[float]:
        """
        Computes the simple moving average (SMA) for a list of values.
        """
        if not data_points or window_size <= 0:
            return []
        
        averages = []
        for i in range(len(data_points)):
            start_idx = max(0, i - window_size + 1)
            window = data_points[start_idx:i + 1]
            averages.append(sum(window) / len(window))
        return averages

    def detect_rate_of_change(self, data_points: List[float]) -> float:
        """
        Calculates the general slope/trend rate of change between the start and end of the window.
        """
        if len(data_points) < 2:
            return 0.0
        return (data_points[-1] - data_points[0]) / len(data_points)
