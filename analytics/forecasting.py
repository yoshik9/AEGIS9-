"""
Forecasting Analytics
=====================
Implements simple forecasting algorithms (e.g. linear extrapolation, exponential smoothing)
to project future resource utilization and preempt potential system exhaustion.
"""

from typing import List

class ResourceForecaster:
    """
    Predicts future values of metrics based on historical observations.
    """
    def __init__(self):
        pass

    def forecast_linear(self, data_points: List[float], steps_ahead: int) -> List[float]:
        """
        Generates a linear forecast using simple linear regression coefficients.
        """
        n = len(data_points)
        if n < 2 or steps_ahead <= 0:
            return []

        # Simple linear regression: y = mx + c
        x_mean = sum(range(n)) / n
        y_mean = sum(data_points) / n

        numerator = sum((i - x_mean) * (data_points[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            # Constant values
            return [data_points[-1]] * steps_ahead

        slope = numerator / denominator
        intercept = y_mean - slope * x_mean

        forecasted_values = []
        for step in range(1, steps_ahead + 1):
            future_x = n - 1 + step
            forecasted_values.append(slope * future_x + intercept)

        return forecasted_values

    def forecast_exponential_smoothing(self, data_points: List[float], alpha: float, steps_ahead: int) -> List[float]:
        """
        Generates a forecast using simple exponential smoothing.
        """
        if not data_points or steps_ahead <= 0:
            return []
        
        # Calculate level/smoothed value up to the last element
        level = data_points[0]
        for val in data_points[1:]:
            level = alpha * val + (1 - alpha) * level

        # For simple exponential smoothing, all future forecasts are equal to the last level.
        return [level] * steps_ahead
