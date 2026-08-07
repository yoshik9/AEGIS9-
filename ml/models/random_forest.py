"""
AEGIS ML Module — Random Forest Anomaly Classifier
=====================================================
Implements supervised anomaly detection using Random Forest (scikit-learn) on
NASA MSL and SMAP spacecraft telemetry datasets.

Pipeline:
    1. Load pre-engineered 2D features from datasets/processed/*_engineered.npz
    2. Train RandomForestClassifier on a stratified train split from the labelled
       test window (ground-truth labels provided for the test window only)
    3. Predict anomaly labels on the held-out evaluation split
    4. Evaluate against ground-truth labels:
         - Accuracy
         - Precision, Recall, F1-score
         - Confusion Matrix
         - ROC-AUC (using predict_proba scores)
         - Training Time, Inference Time
    5. Generate Feature Importance plot
    6. Persist:
         - Trained model → saved_models/
         - Evaluation metrics (JSON) → reports/generated/
         - Feature importance + confusion matrix + anomaly visualisation plots
           → reports/generated/figures/

Usage (standalone):
    python -m ml.models.random_forest

Notes on Labels:
    The NASA SMAP/MSL benchmark provides ground-truth only for the test window.
    We derive a reproducible stratified internal train/eval split from
    X_test_2d / y_test_2d so that the RF can be supervised.  A fixed random
    seed (_SPLIT_SEED) guarantees full reproducibility.
"""

import json
import logging
import pickle
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("RandomForestClassifier_AEGIS")

# ---------------------------------------------------------------------------
# Path helpers (resolve relative to project root regardless of CWD)
# ---------------------------------------------------------------------------
_BASE_DIR = Path(__file__).resolve().parents[2]
_PROCESSED_DIR = _BASE_DIR / "datasets" / "processed"
_SAVED_MODELS_DIR = _BASE_DIR / "saved_models"
_REPORTS_DIR = _BASE_DIR / "reports" / "generated"
_FIGURES_DIR = _REPORTS_DIR / "figures"

# Matplotlib aesthetic setup (consistent across all AEGIS ML modules)
plt.style.use(
    "seaborn-v0_8-darkgrid"
    if "seaborn-v0_8-darkgrid" in plt.style.available
    else "default"
)
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#cccccc"
plt.rcParams["axes.linewidth"] = 0.8

# ---------------------------------------------------------------------------
# Default hyperparameters
# ---------------------------------------------------------------------------
DEFAULT_PARAMS: Dict[str, Any] = {
    "n_estimators": 200,        # More trees -> lower variance; 200 is a solid default
    "max_depth": None,          # Fully grown trees; regularise via min_samples_leaf
    "min_samples_split": 5,     # Avoid splitting on very small nodes
    "min_samples_leaf": 2,      # Minimum leaf size to avoid overfitting
    "max_features": "sqrt",     # sqrt(n_features) per split -- RF standard practice
    "class_weight": "balanced", # Compensate for class imbalance in telemetry data
    "random_state": 42,         # Reproducibility
    "n_jobs": -1,               # Parallel tree building with all CPU cores
    "verbose": 0,
}

# Fixed seed for internal train/val split (separate from model random_state)
_SPLIT_SEED: int = 7

# Fraction of labelled data used for RF training (rest = evaluation)
_TRAIN_FRACTION: float = 0.70


# ===========================================================================
# Data Loading
# ===========================================================================

def _load_processed_fallback(pdir: Path, mission: str) -> Dict[str, np.ndarray]:
    """
    Fallback helper: loads the standard preprocessed .npz (X_train/X_test/y_test)
    when the engineered archive is unavailable or corrupted.

    Args:
        pdir   : Directory containing processed .npz files.
        mission: Mission identifier ("MSL" or "SMAP").

    Returns:
        Dict with keys: X_train, X_test, y_train, y_test, mission.

    Raises:
        FileNotFoundError: If fallback .npz is also missing.
    """
    npz_path = pdir / f"{mission.lower()}_processed.npz"
    if not npz_path.exists():
        raise FileNotFoundError(
            f"Fallback processed dataset not found at {npz_path}. "
            "Re-run preprocessing.py to regenerate it."
        )
    logger.info(f"[{mission}] Loading fallback preprocessed dataset: {npz_path}")
    data   = np.load(npz_path, allow_pickle=True)
    X_test = data["X_test"].astype(np.float32)
    y_test = data["y_test"].astype(int)

    # Derive an internal supervised split from the labelled test window
    X_train_rf, X_test_rf, y_train_rf, y_test_rf = train_test_split(
        X_test, y_test,
        train_size=_TRAIN_FRACTION,
        random_state=_SPLIT_SEED,
        stratify=y_test if len(np.unique(y_test)) > 1 else None,
    )
    logger.info(
        f"[{mission}] Fallback split -- X_train_rf: {X_train_rf.shape}, "
        f"X_test_rf: {X_test_rf.shape}  (anomaly ratio: {np.mean(y_test_rf):.2%})"
    )
    return {
        "X_train": X_train_rf,
        "X_test": X_test_rf,
        "y_train": y_train_rf,
        "y_test": y_test_rf,
        "mission": mission,
    }


def load_engineered_data(mission: str, processed_dir: Optional[Path] = None) -> Dict[str, np.ndarray]:
    """
    Loads 2D engineered feature arrays from the pre-saved .npz archive and
    constructs a supervised train/test split from the labelled test window.

    The NASA benchmark provides ground-truth labels only for the test
    window (y_test_2d).  We derive a reproducible internal split so that
    the Random Forest can be trained with supervision.

    Args:
        mission      : "MSL" or "SMAP" (case-insensitive).
        processed_dir: Override path to datasets/processed/.

    Returns:
        Dict with keys: X_train, X_test, y_train, y_test, mission.

    Raises:
        FileNotFoundError: If neither engineered nor fallback .npz is found.
    """
    pdir    = Path(processed_dir) if processed_dir else _PROCESSED_DIR
    mission = mission.upper()
    npz_path = pdir / f"{mission.lower()}_engineered.npz"

    if not npz_path.exists():
        raise FileNotFoundError(f"Engineered dataset not found at {npz_path}.")

    try:
        logger.info(f"Loading engineered dataset: {npz_path}")
        data = np.load(npz_path, allow_pickle=True)
        X_2d = data["X_test_2d"].astype(np.float32)
        y_2d = data["y_test_2d"].astype(int)

        # Stratified split to maintain anomaly class distribution
        unique_classes = np.unique(y_2d)
        stratify_arg   = y_2d if len(unique_classes) > 1 else None

        X_train_rf, X_test_rf, y_train_rf, y_test_rf = train_test_split(
            X_2d, y_2d,
            train_size=_TRAIN_FRACTION,
            random_state=_SPLIT_SEED,
            stratify=stratify_arg,
        )

        logger.info(
            f"[{mission}] Supervised split -- "
            f"X_train_rf: {X_train_rf.shape} (anomaly ratio: {np.mean(y_train_rf):.2%}), "
            f"X_test_rf: {X_test_rf.shape}  (anomaly ratio: {np.mean(y_test_rf):.2%})"
        )
        return {
            "X_train": X_train_rf,
            "X_test": X_test_rf,
            "y_train": y_train_rf,
            "y_test": y_test_rf,
            "mission": mission,
        }

    except Exception as e:
        # Catches BadZipFile, KeyError, ValueError, OSError, etc. from corrupt archives
        logger.warning(
            f"[{mission}] Could not read engineered dataset ({type(e).__name__}: {e}). "
            "Falling back to *_processed.npz ..."
        )
        return _load_processed_fallback(pdir, mission)


# ===========================================================================
# Model Building
# ===========================================================================

def build_random_forest(
    n_estimators: int = DEFAULT_PARAMS["n_estimators"],
    max_depth: Optional[int] = DEFAULT_PARAMS["max_depth"],
    min_samples_split: int = DEFAULT_PARAMS["min_samples_split"],
    min_samples_leaf: int = DEFAULT_PARAMS["min_samples_leaf"],
    max_features: Any = DEFAULT_PARAMS["max_features"],
    class_weight: Any = DEFAULT_PARAMS["class_weight"],
    random_state: int = DEFAULT_PARAMS["random_state"],
    n_jobs: int = DEFAULT_PARAMS["n_jobs"],
) -> RandomForestClassifier:
    """
    Constructs and returns a configured RandomForestClassifier estimator.

    Parameter Notes
    ---------------
    n_estimators    : 100-300 trees is typical; more trees reduce variance.
    max_depth       : None grows fully-expanded trees; tune for overfitting.
    min_samples_split: Prevents splits on nodes with fewer than this many samples.
    min_samples_leaf : Ensures leaf nodes are sufficiently populated.
    max_features    : "sqrt" is the standard RF heuristic for classification.
    class_weight    : "balanced" automatically adjusts weights inversely
                      proportional to class frequencies -- critical for
                      imbalanced anomaly detection tasks.
    random_state    : Fixed seed for reproducibility.
    n_jobs          : Parallelism over trees; -1 = all available CPU cores.
    """
    logger.info(
        f"Building RandomForestClassifier: n_estimators={n_estimators}, "
        f"max_depth={max_depth}, max_features={max_features}, "
        f"class_weight={class_weight}, random_state={random_state}"
    )
    return RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        min_samples_split=min_samples_split,
        min_samples_leaf=min_samples_leaf,
        max_features=max_features,
        class_weight=class_weight,
        random_state=random_state,
        n_jobs=n_jobs,
        verbose=0,
    )


# ===========================================================================
# Model Training
# ===========================================================================

def train_model(
    model: RandomForestClassifier,
    X_train: np.ndarray,
    y_train: np.ndarray,
) -> Tuple[RandomForestClassifier, float]:
    """
    Fits the Random Forest on labelled training data and records training time.

    Args:
        model  : An uninitialised RandomForestClassifier estimator.
        X_train: 2D float array of shape (n_train, n_features).
        y_train: 1D int array of shape (n_train,) -- binary anomaly labels (0/1).

    Returns:
        (fitted_model, training_time_seconds)
    """
    logger.info(
        f"Training RandomForest on X_train: {X_train.shape} | "
        f"Anomaly ratio: {np.mean(y_train):.2%} ..."
    )
    t0 = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - t0
    logger.info(f"Training complete in {training_time:.3f}s")
    return model, training_time


# ===========================================================================
# Prediction & Label Generation
# ===========================================================================

def predict_anomalies(
    model: RandomForestClassifier,
    X_test: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Generates binary anomaly predictions and probability scores on the test set.

    RandomForestClassifier.predict() returns 0 (normal) or 1 (anomaly) directly.
    predict_proba()[:, 1] gives the probability of the positive class (anomaly),
    which is used as the continuous score for ROC-AUC computation.

    Args:
        model : Fitted RandomForestClassifier.
        X_test: 2D float array of shape (n_test, n_features).

    Returns:
        y_pred        : Binary labels (0=normal, 1=anomaly), shape (n_test,).
        anomaly_scores: Anomaly probability scores (higher -> more anomalous), shape (n_test,).
        inference_time: Wall-clock prediction time in seconds.
    """
    logger.info(f"Running inference on X_test: {X_test.shape} ...")
    t0 = time.perf_counter()

    # Hard binary predictions: 0 or 1
    y_pred = model.predict(X_test).astype(int)

    # Soft probability scores for ROC-AUC: P(anomaly)
    anomaly_scores = model.predict_proba(X_test)[:, 1]

    inference_time = time.perf_counter() - t0

    anomaly_count = int(np.sum(y_pred == 1))
    logger.info(
        f"Inference complete in {inference_time:.4f}s | "
        f"Detected anomalies: {anomaly_count} / {len(y_pred)} "
        f"({anomaly_count / len(y_pred):.2%})"
    )
    return y_pred, anomaly_scores, inference_time


# ===========================================================================
# Evaluation Metrics
# ===========================================================================

def evaluate_predictions(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    anomaly_scores: np.ndarray,
    training_time: float,
    inference_time: float,
    mission: str,
) -> Dict[str, Any]:
    """
    Computes the full evaluation suite against ground-truth anomaly labels.

    Metrics
    -------
    - Accuracy   : (TP + TN) / N -- overall correct classifications.
    - Precision  : TP / (TP + FP) -- fraction of predicted anomalies that are real.
    - Recall     : TP / (TP + FN) -- fraction of true anomalies correctly detected.
    - F1-score   : Harmonic mean of Precision and Recall.
    - Confusion Matrix: [[TN, FP], [FN, TP]] as nested list.
    - ROC-AUC    : Area under the Receiver Operating Characteristic curve.
                   Uses predict_proba anomaly probability scores.
                   Note: meaningful only when both classes are present.
    - Training Time  : Seconds taken to fit the model.
    - Inference Time : Seconds taken to predict the test set.

    Args:
        y_true        : Ground-truth binary labels (0/1).
        y_pred        : Predicted binary labels (0/1).
        anomaly_scores: Continuous anomaly probability scores (higher -> more anomalous).
        training_time : Model fit duration in seconds.
        inference_time: Inference duration in seconds.
        mission       : Spacecraft name ("MSL" / "SMAP").

    Returns:
        Dict containing all computed metrics.
    """
    logger.info(f"[{mission}] Computing evaluation metrics ...")

    accuracy  = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall    = recall_score(y_true, y_pred, zero_division=0)
    f1        = f1_score(y_true, y_pred, zero_division=0)
    cm        = confusion_matrix(y_true, y_pred)

    # ROC-AUC requires both classes present in ground truth
    unique_classes = np.unique(y_true)
    if len(unique_classes) == 2:
        roc_auc = roc_auc_score(y_true, anomaly_scores)
        logger.info(f"[{mission}] ROC-AUC: {roc_auc:.4f}")
    else:
        roc_auc = None
        logger.warning(
            f"[{mission}] ROC-AUC not computed: only class(es) {unique_classes} present in y_true."
        )

    tn, fp, fn, tp = cm.ravel()

    metrics = {
        "mission": mission,
        "model": "RandomForest",
        "accuracy": round(float(accuracy), 6),
        "precision": round(float(precision), 6),
        "recall": round(float(recall), 6),
        "f1_score": round(float(f1), 6),
        "roc_auc": round(float(roc_auc), 6) if roc_auc is not None else None,
        "confusion_matrix": cm.tolist(),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
        "total_test_samples": len(y_true),
        "actual_anomalies": int(np.sum(y_true == 1)),
        "predicted_anomalies": int(np.sum(y_pred == 1)),
        "training_time_sec": round(training_time, 4),
        "inference_time_sec": round(inference_time, 6),
        "throughput_samples_per_sec": round(len(y_true) / inference_time, 1) if inference_time > 0 else None,
    }

    # Log metrics summary
    logger.info(
        f"[{mission}] Metrics -> Accuracy: {accuracy:.4f} | Precision: {precision:.4f} | "
        f"Recall: {recall:.4f} | F1: {f1:.4f} | ROC-AUC: {roc_auc if roc_auc else 'N/A'}"
    )
    logger.info(
        f"[{mission}] Confusion Matrix:\n"
        f"  TN={tn}  FP={fp}\n"
        f"  FN={fn}  TP={tp}"
    )

    return metrics


# ===========================================================================
# Persistence -- Model & Metrics
# ===========================================================================

def save_model(model: RandomForestClassifier, mission: str, output_dir: Optional[Path] = None) -> Path:
    """
    Serialises the trained Random Forest model to disk using pickle.

    Args:
        model     : Fitted RandomForestClassifier instance.
        mission   : Mission name used in the filename.
        output_dir: Override default saved_models/ directory.

    Returns:
        Path to the saved .pkl file.
    """
    out_dir = Path(output_dir) if output_dir else _SAVED_MODELS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    model_path = out_dir / f"random_forest_{mission.lower()}.pkl"
    with open(model_path, "wb") as fh:
        pickle.dump(model, fh, protocol=pickle.HIGHEST_PROTOCOL)

    logger.info(f"[{mission}] Model saved -> {model_path} ({model_path.stat().st_size:,} bytes)")
    return model_path


def save_metrics(metrics: Dict[str, Any], mission: str, output_dir: Optional[Path] = None) -> Path:
    """
    Writes evaluation metrics dictionary to a human-readable JSON file.

    Args:
        metrics   : Evaluation metrics dict from evaluate_predictions().
        mission   : Mission name used in the filename.
        output_dir: Override default reports/generated/ directory.

    Returns:
        Path to the saved .json file.
    """
    out_dir = Path(output_dir) if output_dir else _REPORTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    metrics_path = out_dir / f"random_forest_{mission.lower()}_metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=4)

    logger.info(f"[{mission}] Metrics saved -> {metrics_path}")
    return metrics_path


# ===========================================================================
# Visualisation
# ===========================================================================

def _metrics_summary_str(y_true: np.ndarray, y_pred: np.ndarray, scores: np.ndarray) -> str:
    """Formats a one-line metrics summary string for figure captions."""
    acc  = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, zero_division=0)
    rec  = recall_score(y_true, y_pred, zero_division=0)
    f1   = f1_score(y_true, y_pred, zero_division=0)
    try:
        auc = roc_auc_score(y_true, scores)
        auc_str = f"ROC-AUC: {auc:.4f}"
    except Exception:
        auc_str = "ROC-AUC: N/A"
    return (
        f"Accuracy: {acc:.4f} | Precision: {prec:.4f} | Recall: {rec:.4f} | "
        f"F1: {f1:.4f} | {auc_str}  (Random Forest)"
    )


def plot_confusion_matrix(
    metrics: Dict[str, Any],
    output_dir: Optional[Path] = None,
) -> Path:
    """
    Renders and saves a styled confusion matrix heatmap for the mission.

    The plot includes:
        - Annotated confusion matrix cells (TN / FP / FN / TP)
        - Class-labelled axes (Normal / Anomaly)
        - Mission and model title

    Args:
        metrics   : Evaluation metrics dict (must contain confusion_matrix and mission).
        output_dir: Override default reports/generated/figures/ directory.

    Returns:
        Path to the saved PNG file.
    """
    out_dir = Path(output_dir) if output_dir else _FIGURES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    mission = metrics["mission"]
    cm = np.array(metrics["confusion_matrix"])

    fig, ax = plt.subplots(figsize=(7, 6))
    fig.patch.set_facecolor("#1a1a2e")
    ax.set_facecolor("#16213e")

    # Heatmap with diverging palette (dark = low, bright = high count)
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="YlOrRd",
        linewidths=1.5,
        linecolor="#1a1a2e",
        ax=ax,
        annot_kws={"size": 18, "weight": "bold", "color": "#1a1a2e"},
        cbar_kws={"shrink": 0.8},
        xticklabels=["Normal", "Anomaly"],
        yticklabels=["Normal", "Anomaly"],
    )

    ax.set_title(
        f"Random Forest -- Confusion Matrix\n{mission} Spacecraft Telemetry",
        color="white", fontsize=14, fontweight="bold", pad=12,
    )
    ax.set_xlabel("Predicted Label", color="white", fontsize=11, labelpad=8)
    ax.set_ylabel("True Label", color="white", fontsize=11, labelpad=8)
    ax.tick_params(colors="white", labelsize=10)
    ax.xaxis.label.set_color("white")
    ax.yaxis.label.set_color("white")

    # Style colourbar tick labels
    cbar = ax.collections[0].colorbar
    cbar.ax.tick_params(colors="white")

    # Annotate cell labels (TN / FP / FN / TP)
    cell_labels = [["TN", "FP"], ["FN", "TP"]]
    for i in range(2):
        for j in range(2):
            ax.text(
                j + 0.5, i + 0.85,
                cell_labels[i][j],
                ha="center", va="center",
                color="white", fontsize=9, alpha=0.7,
            )

    plt.tight_layout()
    out_path = out_dir / f"random_forest_{mission.lower()}_confusion_matrix.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    logger.info(f"[{mission}] Confusion matrix plot saved -> {out_path}")
    return out_path


def plot_feature_importance(
    model: RandomForestClassifier,
    mission: str,
    n_top: int = 30,
    output_dir: Optional[Path] = None,
) -> Path:
    """
    Renders and saves a horizontal bar chart of the top-N most important features
    as determined by the Random Forest's mean decrease in impurity (MDI).

    Args:
        model     : Fitted RandomForestClassifier (must expose feature_importances_).
        mission   : Mission identifier for title and filename.
        n_top     : Maximum number of top features to display.
        output_dir: Override default reports/generated/figures/ directory.

    Returns:
        Path to the saved PNG file.
    """
    out_dir = Path(output_dir) if output_dir else _FIGURES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    importances = model.feature_importances_
    n_features  = len(importances)
    n_show      = min(n_top, n_features)

    # Sort descending and take top-N
    sorted_idx = np.argsort(importances)[::-1][:n_show]
    top_names  = [f"F{i}" for i in sorted_idx]
    top_vals   = importances[sorted_idx]

    # Normalised colour intensity based on importance magnitude
    norm_vals = top_vals / (top_vals.max() + 1e-12)
    colours   = plt.cm.plasma(0.3 + 0.65 * norm_vals)  # type: ignore[attr-defined]

    fig, ax = plt.subplots(figsize=(10, max(5, n_show * 0.35)))
    fig.patch.set_facecolor("#0d0d1a")
    ax.set_facecolor("#12122a")

    bars = ax.barh(
        range(n_show), top_vals[::-1],
        color=colours[::-1], edgecolor="#2a2a4a", linewidth=0.6,
    )

    # Value annotations on each bar
    for bar, val in zip(bars, top_vals[::-1]):
        ax.text(
            bar.get_width() + top_vals.max() * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.4f}",
            va="center", ha="left", color="#e0e0f0", fontsize=7.5,
        )

    ax.set_yticks(range(n_show))
    ax.set_yticklabels(top_names[::-1], color="#e0e0f0", fontsize=8)
    ax.set_xlabel("Mean Decrease in Impurity (MDI)", color="#e0e0f0", fontsize=10, labelpad=8)
    ax.set_title(
        f"AEGIS -- Random Forest Feature Importance | {mission} Telemetry\n"
        f"Top {n_show} of {n_features} engineered features",
        color="#e0e0f0", fontsize=13, fontweight="bold", pad=12,
    )
    ax.tick_params(colors="#e0e0f0", labelsize=8)
    ax.spines[:].set_color("#2a2a4a")
    ax.grid(axis="x", color="#2a2a4a", lw=0.4, alpha=0.6)

    plt.tight_layout()
    out_path = out_dir / f"random_forest_{mission.lower()}_feature_importance.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    logger.info(f"[{mission}] Feature importance plot saved -> {out_path}")
    return out_path


def plot_anomaly_visualization(
    X_test: np.ndarray,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    anomaly_scores: np.ndarray,
    mission: str,
    output_dir: Optional[Path] = None,
    max_timesteps: int = 2000,
) -> Path:
    """
    Generates a 3-panel anomaly visualisation plot:

    Panel 1 -- Telemetry Signal (Feature 0):
        Time-series of the first sensor channel overlaid with true and predicted anomaly regions.
    Panel 2 -- Anomaly Probability Score:
        Continuous RF probability score across time.  Horizontal decision threshold at 0.5.
    Panel 3 -- Anomaly Detection Comparison:
        Side-by-side binary comparison of ground-truth vs RF-predicted labels.

    Args:
        X_test        : 2D test feature array (n_test, n_features).
        y_true        : Ground-truth binary labels (0/1).
        y_pred        : Predicted binary labels (0/1).
        anomaly_scores: Continuous anomaly probability scores (higher -> more anomalous).
        mission       : Mission identifier for title and filename.
        output_dir    : Override default reports/generated/figures/ directory.
        max_timesteps : Cap timesteps shown for readability (avoids overplotting).

    Returns:
        Path to the saved PNG figure.
    """
    out_dir = Path(output_dir) if output_dir else _FIGURES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    # Limit to max_timesteps for visual clarity
    n = min(len(y_true), max_timesteps)
    t = np.arange(n)
    signal = X_test[:n, 0]             # Feature 0 as representative telemetry signal
    scores = anomaly_scores[:n]
    gt     = y_true[:n]
    pred   = y_pred[:n]

    # RF decision threshold at probability 0.5
    threshold = 0.5

    # -- Figure layout -------------------------------------------------------
    fig = plt.figure(figsize=(16, 11), facecolor="#0d0d1a")
    gs = gridspec.GridSpec(3, 1, hspace=0.45, figure=fig)

    dark_bg   = "#12122a"
    grid_col  = "#2a2a4a"
    text_col  = "#e0e0f0"
    blue_sig  = "#4fc3f7"
    red_anom  = "#ef5350"
    green_gt  = "#66bb6a"
    orange_pr = "#ffa726"

    # -- Panel 1: Telemetry Signal -------------------------------------------
    ax1 = fig.add_subplot(gs[0])
    ax1.set_facecolor(dark_bg)
    ax1.plot(t, signal, color=blue_sig, lw=0.8, alpha=0.85, label="Telemetry Signal (F0)")

    # Shade true anomaly windows
    in_gt_anom, gt_start = False, 0
    first_gt = True
    for i, val in enumerate(np.append(gt, 0)):
        if val == 1 and not in_gt_anom:
            gt_start, in_gt_anom = i, True
        elif val == 0 and in_gt_anom:
            lbl = "True Anomaly" if first_gt else ""
            ax1.axvspan(gt_start, i, color=red_anom, alpha=0.20, label=lbl)
            in_gt_anom = False
            first_gt = False

    # Shade predicted anomaly windows
    in_pred_anom, pred_start = False, 0
    first_pred = True
    for i, val in enumerate(np.append(pred, 0)):
        if val == 1 and not in_pred_anom:
            pred_start, in_pred_anom = i, True
        elif val == 0 and in_pred_anom:
            lbl = "Predicted Anomaly" if first_pred else ""
            ax1.axvspan(pred_start, i, color=orange_pr, alpha=0.15, label=lbl)
            in_pred_anom = False
            first_pred = False

    ax1.set_title(
        f"AEGIS -- Random Forest Anomaly Detection | {mission} Telemetry",
        color=text_col, fontsize=13, fontweight="bold", pad=10,
    )
    ax1.set_ylabel("Signal Value", color=text_col, fontsize=10)
    ax1.tick_params(colors=text_col, labelsize=8)
    ax1.grid(color=grid_col, lw=0.4, alpha=0.6)
    ax1.spines[:].set_color(grid_col)
    ax1.legend(loc="upper right", fontsize=8, facecolor="#1a1a3e",
               labelcolor=text_col, framealpha=0.8)

    # -- Panel 2: Anomaly Probability Score ----------------------------------
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor(dark_bg)
    ax2.plot(t, scores, color="#ab47bc", lw=0.9, alpha=0.9, label="RF Anomaly Probability")
    ax2.axhline(threshold, color=orange_pr, lw=1.2, ls="--", alpha=0.8,
                label=f"Decision Threshold = {threshold:.1f}")
    ax2.fill_between(t, scores, threshold, where=(scores > threshold),
                     color=red_anom, alpha=0.25, label="Above Threshold")

    ax2.set_ylim(-0.05, 1.05)
    ax2.set_ylabel("Anomaly Probability", color=text_col, fontsize=10)
    ax2.tick_params(colors=text_col, labelsize=8)
    ax2.grid(color=grid_col, lw=0.4, alpha=0.6)
    ax2.spines[:].set_color(grid_col)
    ax2.legend(loc="upper right", fontsize=8, facecolor="#1a1a3e",
               labelcolor=text_col, framealpha=0.8)

    # -- Panel 3: Ground Truth vs Predicted Binary Labels --------------------
    ax3 = fig.add_subplot(gs[2])
    ax3.set_facecolor(dark_bg)
    ax3.step(t, gt,   where="post", color=green_gt,  lw=1.3, alpha=0.85, label="Ground Truth")
    ax3.step(t, pred, where="post", color=orange_pr, lw=1.0, alpha=0.75,
             linestyle="--", label="RF Predicted")
    ax3.set_ylabel("Anomaly Label", color=text_col, fontsize=10)
    ax3.set_xlabel("Timestep", color=text_col, fontsize=10)
    ax3.set_yticks([0, 1])
    ax3.set_yticklabels(["Normal", "Anomaly"], color=text_col, fontsize=9)
    ax3.tick_params(colors=text_col, labelsize=8)
    ax3.grid(color=grid_col, lw=0.4, alpha=0.6)
    ax3.spines[:].set_color(grid_col)
    ax3.legend(loc="upper right", fontsize=8, facecolor="#1a1a3e",
               labelcolor=text_col, framealpha=0.8)

    # Footer caption with full metrics
    caption = _metrics_summary_str(y_true[:n], y_pred[:n], anomaly_scores[:n])
    fig.text(0.5, 0.01, caption, ha="center", va="bottom",
             color="#aaaacc", fontsize=9, style="italic")

    out_path = out_dir / f"random_forest_{mission.lower()}_anomaly_visualization.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    logger.info(f"[{mission}] Anomaly visualisation saved -> {out_path}")
    return out_path


# ===========================================================================
# End-to-End Pipeline
# ===========================================================================

def run_random_forest_pipeline(
    mission: str,
    params: Optional[Dict[str, Any]] = None,
    processed_dir: Optional[Path] = None,
    models_dir: Optional[Path] = None,
    reports_dir: Optional[Path] = None,
    figures_dir: Optional[Path] = None,
    max_viz_timesteps: int = 2000,
    n_importance_features: int = 30,
) -> Dict[str, Any]:
    """
    Executes the complete Random Forest anomaly classification pipeline for one mission.

    Steps
    -----
    1. Load pre-engineered 2D dataset from datasets/processed/.
    2. Construct supervised train/test split from the labelled test window.
    3. Build RandomForestClassifier with specified (or default) hyperparameters.
    4. Train on supervised training partition.
    5. Predict anomaly labels + probability scores on the evaluation partition.
    6. Evaluate against ground-truth y_test.
    7. Save:
         a. Trained model (.pkl)                -> saved_models/
         b. Evaluation metrics (.json)          -> reports/generated/
         c. Confusion matrix plot (.png)        -> reports/generated/figures/
         d. Feature importance plot (.png)      -> reports/generated/figures/
         e. Anomaly visualisation plot (.png)   -> reports/generated/figures/

    Args:
        mission              : "MSL" or "SMAP".
        params               : RandomForest hyperparameter overrides. Missing keys
                               fall back to DEFAULT_PARAMS.
        processed_dir        : Override path to datasets/processed/.
        models_dir           : Override path to saved_models/.
        reports_dir          : Override path to reports/generated/.
        figures_dir          : Override path to reports/generated/figures/.
        max_viz_timesteps    : Maximum timesteps rendered in anomaly visualisation plot.
        n_importance_features: Number of top features to display in importance plot.

    Returns:
        Dict containing all metrics, file paths, and dataset shapes.
    """
    logger.info("=" * 60)
    logger.info(f"  AEGIS -- Random Forest Pipeline | Mission: {mission}")
    logger.info("=" * 60)

    # -- 1. Merge hyperparameters --------------------------------------------
    effective_params = dict(DEFAULT_PARAMS)
    if params:
        effective_params.update(params)

    # -- 2. Load data (supervised split from labelled window) ----------------
    data    = load_engineered_data(mission, processed_dir=processed_dir)
    X_train = data["X_train"]
    X_test  = data["X_test"]
    y_train = data["y_train"]
    y_test  = data["y_test"]

    # -- 3. Build model ------------------------------------------------------
    model = build_random_forest(
        n_estimators     = effective_params["n_estimators"],
        max_depth        = effective_params["max_depth"],
        min_samples_split= effective_params["min_samples_split"],
        min_samples_leaf = effective_params["min_samples_leaf"],
        max_features     = effective_params["max_features"],
        class_weight     = effective_params["class_weight"],
        random_state     = effective_params["random_state"],
        n_jobs           = effective_params["n_jobs"],
    )

    # -- 4. Train ------------------------------------------------------------
    model, training_time = train_model(model, X_train, y_train)

    # -- 5. Predict ----------------------------------------------------------
    y_pred, anomaly_scores, inference_time = predict_anomalies(model, X_test)

    # -- 6. Evaluate ---------------------------------------------------------
    metrics = evaluate_predictions(
        y_true=y_test,
        y_pred=y_pred,
        anomaly_scores=anomaly_scores,
        training_time=training_time,
        inference_time=inference_time,
        mission=mission,
    )
    # Include hyperparameters used in metrics record
    metrics["hyperparameters"] = {k: str(v) for k, v in effective_params.items()}

    # -- 7. Save model -------------------------------------------------------
    model_path = save_model(model, mission, output_dir=models_dir)
    metrics["model_path"] = str(model_path)

    # -- 8. Save metrics JSON ------------------------------------------------
    metrics_path = save_metrics(metrics, mission, output_dir=reports_dir)
    metrics["metrics_path"] = str(metrics_path)

    # -- 9. Save plots -------------------------------------------------------
    cm_path = plot_confusion_matrix(metrics, output_dir=figures_dir)
    fi_path = plot_feature_importance(
        model, mission,
        n_top=n_importance_features,
        output_dir=figures_dir,
    )
    viz_path = plot_anomaly_visualization(
        X_test=X_test,
        y_true=y_test,
        y_pred=y_pred,
        anomaly_scores=anomaly_scores,
        mission=mission,
        output_dir=figures_dir,
        max_timesteps=max_viz_timesteps,
    )
    metrics["confusion_matrix_plot"]     = str(cm_path)
    metrics["feature_importance_plot"]   = str(fi_path)
    metrics["anomaly_visualization_plot"] = str(viz_path)

    logger.info(f"[{mission}] Pipeline complete.")
    logger.info(f"  Model   -> {model_path}")
    logger.info(f"  Metrics -> {metrics_path}")
    logger.info(f"  Plots   -> {cm_path.parent}")

    return metrics


# ===========================================================================
# Entry Point
# ===========================================================================

if __name__ == "__main__":
    """
    Run Random Forest anomaly classification on both MSL and SMAP missions.

    Custom hyperparameter overrides can be passed via the `params` argument.
    Default parameters are used unless explicitly overridden.
    """

    all_results: Dict[str, Any] = {}

    for mission_name in ["MSL", "SMAP"]:
        try:
            result = run_random_forest_pipeline(
                mission=mission_name,
                # Uncomment and edit to override specific hyperparameters:
                # params={
                #     "n_estimators": 300,
                #     "max_depth":    20,
                #     "class_weight": "balanced",
                #     "random_state": 42,
                # },
            )

            all_results[mission_name] = result

            # Print concise summary table
            print(f"\n{'-' * 55}")
            print(f"  {mission_name} -- Random Forest Results")
            print(f"{'-' * 55}")
            summary_keys = [
                "accuracy", "precision", "recall", "f1_score", "roc_auc",
                "training_time_sec", "inference_time_sec",
                "actual_anomalies", "predicted_anomalies",
                "total_test_samples",
            ]
            for key in summary_keys:
                val = result.get(key, "N/A")
                label = key.replace("_", " ").title()
                print(f"  {label:<30}: {val}")
            print()

        except FileNotFoundError as e:
            logger.error(f"[{mission_name}] Dataset not found: {e}")
        except Exception as e:
            logger.error(f"[{mission_name}] Pipeline failed: {e}", exc_info=True)

    # Save combined results summary
    if all_results:
        combined_path = _REPORTS_DIR / "random_forest_all_missions_summary.json"
        _REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        with open(combined_path, "w", encoding="utf-8") as fh:
            json.dump(all_results, fh, indent=4)
        logger.info(f"Combined results saved -> {combined_path}")
