"""
AEGIS Telemetry Anomaly Detection — Model Evaluation Entrypoint
===============================================================
Top-level entrypoint wrapper for the AEGIS model evaluation module.
"""

import sys
from pathlib import Path

# Add project root to sys.path
_BASE_DIR = Path(__file__).resolve().parent
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))

from ml.evaluation.evaluation import evaluate_all_trained_models

if __name__ == "__main__":
    evaluate_all_trained_models()
