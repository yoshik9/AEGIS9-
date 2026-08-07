"""
AEGIS ML Evaluation Sub-package
================================
Provides standard model evaluation, metric calculations, visualization,
cross-model comparison, ranking, and model selection.
"""

from ml.evaluation.evaluation import (
    ModelEvaluator,
    evaluate_all_trained_models,
    load_model,
    load_test_dataset,
)
from ml.evaluation.model_comparison import (
    ModelComparator,
    run_full_comparison_pipeline,
)

__all__ = [
    "ModelEvaluator",
    "ModelComparator",
    "evaluate_all_trained_models",
    "load_model",
    "load_test_dataset",
    "run_full_comparison_pipeline",
]
