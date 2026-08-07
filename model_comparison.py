"""
AEGIS Telemetry Anomaly Detection — Model Comparison Entrypoint
===============================================================
Top-level entrypoint wrapper for the AEGIS model comparison and selection module.
"""

import sys
from pathlib import Path

# Add project root to sys.path
_BASE_DIR = Path(__file__).resolve().parent
if str(_BASE_DIR) not in sys.path:
    sys.path.insert(0, str(_BASE_DIR))

from ml.evaluation.model_comparison import run_full_comparison_pipeline

if __name__ == "__main__":
    run_full_comparison_pipeline()
