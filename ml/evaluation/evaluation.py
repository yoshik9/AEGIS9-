"""
AEGIS ML Module — Model Evaluation
====================================
Provides comprehensive, modular evaluation functions and classes for all trained
telemetry anomaly detection models in AEGIS (Isolation Forest, Random Forest, XGBoost).

Metrics Computed:
    - Accuracy (where applicable)
    - Precision, Recall, F1-Score
    - ROC-AUC (for models providing confidence probabilities / decision functions)
    - Confusion Matrix (TN, FP, FN, TP)
    - Classification Report (dict and formatted text string)
    - Training Time (sec)
    - Inference Time (sec) and Throughput (samples/sec)

Usage (standalone):
    python -m ml.evaluation.evaluation
"""

import json
import logging
import pickle
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np

try:
    import seaborn as sns
except ImportError:
    sns = None

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

# ---------------------------------------------------------------------------
# Logging Setup
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("AEGIS_ModelEvaluator")

# ---------------------------------------------------------------------------
# Base Directories
# ---------------------------------------------------------------------------
_BASE_DIR = Path(__file__).resolve().parents[2]
_SAVED_MODELS_DIR = _BASE_DIR / "saved_models"
_PROCESSED_DIR = _BASE_DIR / "datasets" / "processed"
_REPORTS_DIR = _BASE_DIR / "reports" / "generated"
_FIGURES_DIR = _REPORTS_DIR / "figures"
_SPLIT_SEED = 42

# Matplotlib styling
plt.style.use(
    "seaborn-v0_8-darkgrid"
    if "seaborn-v0_8-darkgrid" in plt.style.available
    else "default"
)
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#cccccc"
plt.rcParams["axes.linewidth"] = 0.8


# ===========================================================================
# Data & Model Loader Helpers
# ===========================================================================

def load_test_dataset(mission: str, processed_dir: Optional[Path] = None) -> Dict[str, np.ndarray]:
    """
    Loads feature arrays (X_test, y_test) for the given mission.

    Args:
        mission      : Dataset mission name ("MSL" or "SMAP").
        processed_dir: Directory containing processed data archives.

    Returns:
        Dict containing "X_test", "y_test", "mission".
    """
    pdir = Path(processed_dir) if processed_dir else _PROCESSED_DIR
    mission_clean = mission.upper()

    eng_file = pdir / f"{mission_clean.lower()}_engineered.npz"
    proc_file = pdir / f"{mission_clean.lower()}_processed.npz"

    loaded = False
    if eng_file.exists():
        try:
            data = np.load(eng_file, allow_pickle=True)
            X_test = data["X_test_2d"].astype(np.float32)
            y_test = data["y_test_2d"].astype(int)
            loaded = True
        except Exception as err:
            logger.warning(f"Could not load engineered archive {eng_file}: {err}. Falling back to processed npz...")

    if not loaded:
        if proc_file.exists():
            data = np.load(proc_file, allow_pickle=True)
            X_test = data["X_test"].astype(np.float32)
            y_test = data["y_test"].astype(int)
        else:
            raise FileNotFoundError(f"No processed dataset found for mission '{mission_clean}' in {pdir}")

    return {
        "X_test": X_test,
        "y_test": y_test,
        "mission": mission_clean,
    }


def load_model(model_path: Path) -> Any:
    """
    Loads a pickled model object from disk.

    Args:
        model_path: Absolute or relative path to the .pkl model file.

    Returns:
        Unpickled scikit-learn or XGBoost model instance.
    """
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(f"Model file not found at: {path}")

    with open(path, "rb") as fh:
        model = pickle.load(fh)
    return model


# ===========================================================================
# ModelEvaluator Class
# ===========================================================================

class ModelEvaluator:
    """
    Encapsulates evaluation logic for telemetry anomaly detection models.
    Supports Isolation Forest (unsupervised) and Random Forest / XGBoost (supervised).
    """

    def __init__(
        self,
        reports_dir: Optional[Path] = None,
        figures_dir: Optional[Path] = None,
    ) -> None:
        self.reports_dir = Path(reports_dir) if reports_dir else _REPORTS_DIR
        self.figures_dir = Path(figures_dir) if figures_dir else _FIGURES_DIR
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.figures_dir.mkdir(parents=True, exist_ok=True)

    def evaluate_predictions(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        anomaly_scores: Optional[np.ndarray] = None,
        training_time_sec: float = 0.0,
        inference_time_sec: float = 0.0,
        model_name: str = "UnknownModel",
        mission: str = "UnknownMission",
        hyperparameters: Optional[Dict[str, Any]] = None,
        model_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Computes all required evaluation metrics from true and predicted labels.

        Returns:
            Dictionary with computed evaluation metrics.
        """
        y_true = np.asarray(y_true, dtype=int)
        y_pred = np.asarray(y_pred, dtype=int)
        total_samples = len(y_true)

        # Standard classification metrics
        acc = accuracy_score(y_true, y_pred)
        prec = precision_score(y_true, y_pred, zero_division=0)
        rec = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)

        # ROC-AUC calculation
        roc_auc = None
        if anomaly_scores is not None and len(np.unique(y_true)) == 2:
            try:
                roc_auc = float(roc_auc_score(y_true, anomaly_scores))
            except Exception as err:
                logger.warning(f"[{mission}][{model_name}] Could not compute ROC-AUC: {err}")

        # Confusion Matrix
        cm = confusion_matrix(y_true, y_pred)
        if cm.shape == (2, 2):
            tn, fp, fn, tp = cm.ravel()
        else:
            tn = fp = fn = tp = 0

        # Classification report (dict + formatted string)
        cls_report_dict = classification_report(
            y_true, y_pred, target_names=["Normal", "Anomaly"], output_dict=True, zero_division=0
        )
        cls_report_str = classification_report(
            y_true, y_pred, target_names=["Normal", "Anomaly"], zero_division=0
        )

        throughput = (
            round(total_samples / inference_time_sec, 1)
            if inference_time_sec > 0
            else None
        )

        metrics = {
            "mission": mission,
            "model": model_name,
            "accuracy": round(float(acc), 6),
            "precision": round(float(prec), 6),
            "recall": round(float(rec), 6),
            "f1_score": round(float(f1), 6),
            "roc_auc": round(float(roc_auc), 6) if roc_auc is not None else None,
            "confusion_matrix": cm.tolist(),
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "true_positives": int(tp),
            "total_test_samples": int(total_samples),
            "actual_anomalies": int(np.sum(y_true == 1)),
            "predicted_anomalies": int(np.sum(y_pred == 1)),
            "training_time_sec": round(training_time_sec, 4),
            "inference_time_sec": round(inference_time_sec, 6),
            "throughput_samples_per_sec": throughput,
            "classification_report_dict": cls_report_dict,
            "classification_report_text": cls_report_str,
            "hyperparameters": hyperparameters or {},
            "model_path": str(model_path) if model_path else None,
        }

        logger.info(
            f"[{mission}][{model_name}] Evaluation complete -> "
            f"Accuracy: {acc:.4f} | Precision: {prec:.4f} | Recall: {rec:.4f} | F1: {f1:.4f} | "
            f"ROC-AUC: {metrics['roc_auc'] if metrics['roc_auc'] is not None else 'N/A'}"
        )
        return metrics

    def evaluate_model_instance(
        self,
        model: Any,
        model_name: str,
        mission: str,
        X_test: np.ndarray,
        y_test: np.ndarray,
        training_time_sec: float = 0.0,
        hyperparameters: Optional[Dict[str, Any]] = None,
        model_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Runs inference and evaluates a model instance on a test dataset.
        """
        logger.info(f"Evaluating {model_name} on {mission} telemetry (shape: {X_test.shape}) ...")

        # Measure wall-clock inference time
        t0 = time.perf_counter()

        if hasattr(model, "predict_proba"):
            # Supervised Classifier (Random Forest / XGBoost)
            y_pred = model.predict(X_test)
            proba = model.predict_proba(X_test)
            anomaly_scores = proba[:, 1] if proba.ndim == 2 and proba.shape[1] > 1 else proba.ravel()
        elif hasattr(model, "decision_function"):
            # Unsupervised Isolation Forest
            raw_pred = model.predict(X_test)
            y_pred = np.where(raw_pred == -1, 1, 0)
            # Higher score = more anomalous
            anomaly_scores = -model.decision_function(X_test)
        else:
            y_pred = model.predict(X_test)
            anomaly_scores = y_pred.astype(float)

        inference_time_sec = time.perf_counter() - t0

        metrics = self.evaluate_predictions(
            y_true=y_test,
            y_pred=y_pred,
            anomaly_scores=anomaly_scores,
            training_time_sec=training_time_sec,
            inference_time_sec=inference_time_sec,
            model_name=model_name,
            mission=mission,
            hyperparameters=hyperparameters,
            model_path=model_path,
        )

        return metrics

    def save_evaluation_report(self, metrics: Dict[str, Any]) -> Path:
        """
        Persists evaluation metrics JSON to reports/generated/.
        """
        model_key = metrics["model"].lower().replace(" ", "_")
        mission_key = metrics["mission"].lower()
        filename = f"{model_key}_{mission_key}_evaluation_report.json"
        report_path = self.reports_dir / filename

        with open(report_path, "w", encoding="utf-8") as fh:
            json.dump(metrics, fh, indent=4)

        logger.info(f"Saved evaluation report -> {report_path}")
        return report_path


# ===========================================================================
# Pipeline Function to Evaluate All Models
# ===========================================================================

def evaluate_all_trained_models(
    saved_models_dir: Optional[Path] = None,
    processed_dir: Optional[Path] = None,
    reports_dir: Optional[Path] = None,
) -> Dict[Tuple[str, str], Dict[str, Any]]:
    """
    Discovers all trained model pickle files in saved_models/, loads the matching
    telemetry test data, evaluates performance, and saves individual reports.

    Returns:
        Dict mapping (model_name, mission) to metrics dictionary.
    """
    sm_dir = Path(saved_models_dir) if saved_models_dir else _SAVED_MODELS_DIR
    pr_dir = Path(processed_dir) if processed_dir else _PROCESSED_DIR
    evaluator = ModelEvaluator(reports_dir=reports_dir)

    all_metrics: Dict[Tuple[str, str], Dict[str, Any]] = {}

    model_files = list(sm_dir.glob("*.pkl"))
    if not model_files:
        logger.warning(f"No pickle model files found in {sm_dir}")
        return all_metrics

    for model_path in sorted(model_files):
        fname = model_path.name
        if fname.startswith("best_model"):
            continue  # Skip best model alias file

        # Parse model name and mission
        if "isolation_forest" in fname:
            model_name = "IsolationForest"
        elif "random_forest" in fname:
            model_name = "RandomForest"
        elif "xgboost" in fname:
            model_name = "XGBoost"
        else:
            model_name = fname.replace(".pkl", "").title()

        if "_msl" in fname:
            mission = "MSL"
        elif "_smap" in fname:
            mission = "SMAP"
        else:
            mission = "UNKNOWN"

        # Read prior metric JSON to extract training time / hyperparameters if available
        json_candidates = list((evaluator.reports_dir).glob(f"*{model_name.lower()}*{mission.lower()}*.json"))
        prior_training_time = 0.0
        hyperparams = {}
        if json_candidates:
            try:
                with open(json_candidates[0], "r") as fh:
                    prior_data = json.load(fh)
                    prior_training_time = prior_data.get("training_time_sec", 0.0)
                    hyperparams = prior_data.get("hyperparameters", {})
            except Exception:
                pass

        try:
            model = load_model(model_path)
            dataset = load_test_dataset(mission, processed_dir=pr_dir)
            X_test, y_test = dataset["X_test"], dataset["y_test"]

            # For supervised models (RF / XGBoost), retrieve evaluation split matching training split
            if model_name in ("RandomForest", "XGBoost"):
                _, X_eval, _, y_eval = train_test_split(
                    X_test,
                    y_test,
                    test_size=0.5,
                    random_state=_SPLIT_SEED,
                    stratify=y_test,
                )
                eval_X, eval_y = X_eval, y_eval
            else:
                eval_X, eval_y = X_test, y_test

            metrics = evaluator.evaluate_model_instance(
                model=model,
                model_name=model_name,
                mission=mission,
                X_test=eval_X,
                y_test=eval_y,
                training_time_sec=prior_training_time,
                hyperparameters=hyperparams,
                model_path=str(model_path),
            )

            evaluator.save_evaluation_report(metrics)
            all_metrics[(model_name, mission)] = metrics

        except Exception as err:
            logger.error(f"Failed evaluating model file {model_path}: {err}", exc_info=True)

    return all_metrics


# ===========================================================================
# Execution Entry Point
# ===========================================================================

if __name__ == "__main__":
    logger.info("Starting AEGIS Model Evaluation module execution ...")
    results = evaluate_all_trained_models()
    logger.info(f"Evaluation complete. Benchmark results obtained for {len(results)} models.")
