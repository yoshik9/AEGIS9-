"""
AEGIS ML Inference Package
==========================
Exposes MLInferenceService for performing anomaly predictions using trained models.
"""

from ml.inference.service import MLInferenceService, PredictionResult

__all__ = ["MLInferenceService", "PredictionResult"]
