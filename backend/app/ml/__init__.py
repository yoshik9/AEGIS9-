"""
ML Module — AEGIS
------------------
This package will house all machine learning components.

Planned structure:
    ml/
    ├── detector.py       — Anomaly detection (Isolation Forest, XGBoost)
    ├── explainer.py      — SHAP / LIME based explanations (XAI layer)
    ├── trainer.py        — Model training and persistence
    ├── predictor.py      — Inference pipeline
    └── registry.py       — Model versioning and hot-swap

None of these are implemented yet — this __init__.py documents the intent.
"""
