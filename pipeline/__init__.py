"""
AEGIS Telemetry Processing Pipeline Package
==========================================
Connects NASA telemetry collection, normalization, preprocessing, feature engineering,
ML inference, decision support, alert generation, and prediction history storage.
"""

from pipeline.history import PredictionHistoryStore, PredictionRecord
from pipeline.nasa_collector import NASATelemetryCollector
from pipeline.nasa_adapter import NASATelemetryAdapter
from pipeline.orchestrator import PipelineOrchestrator
from pipeline.operational_intelligence import OperationalIntelligenceEngine, OperationalSummary

__all__ = [
    "NASATelemetryCollector",
    "NASATelemetryAdapter",
    "PredictionHistoryStore",
    "PredictionRecord",
    "PipelineOrchestrator",
    "OperationalIntelligenceEngine",
    "OperationalSummary",
]
