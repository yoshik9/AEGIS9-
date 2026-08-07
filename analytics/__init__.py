# Analytics module exports
from analytics.trends import TrendAnalyzer
from analytics.statistics import DescriptiveStatistics
from analytics.forecasting import ResourceForecaster
from analytics.health_metrics import HealthMetricCalculator

__all__ = [
    "TrendAnalyzer",
    "DescriptiveStatistics",
    "ResourceForecaster",
    "HealthMetricCalculator"
]
