"""
AEGIS ML Module — XGBoost Anomaly Classifier
==============================================
Implements supervised anomaly detection using XGBoost (xgboost.XGBClassifier) on
NASA MSL and SMAP spacecraft telemetry datasets.

Pipeline:
    1. Load pre-engineered 2D features from datasets/processed/*_engineered.npz
    2. Train XGBClassifier on a stratified train split from the labelled
       test window (ground-truth labels provided for the test window only)
    3. Predict anomaly labels on the held-out evaluation split
    4. Evaluate against ground-truth labels:
         - Accuracy
         - Precision, Recall, F1-score
         - Confusion Matrix
         - ROC-AUC (using predict_proba scores)
         - Training Time, Inference Time
    5. Generate Feature Importance plot (MDI / Gain based)
    6. Persist:
         - Trained model → saved_models/
         - Evaluation metrics (JSON) → reports/generated/
         - Feature importance + confusion matrix + anomaly visualisation plots
           → reports/generated/figures/

Usage (standalone):
    python -m ml.models.xgboost_model

Notes on Labels:
    The NASA SMAP/MSL benchmark provides ground-truth only for the test window.
    We derive a reproducible stratified internal train/eval split from
    X_test_2d / y_test_2d so that XGBoost can be supervised. A fixed random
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
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
import xgboost as xgb

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("XGBoostClassifier_AEGIS")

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
    "n_estimators": 200,        # Number of boosting trees
    "max_depth": 6,             # Tree depth cap
    "learning_rate": 0.05,      # Step size shrinkage
    "subsample": 0.8,           # Row sub-sampling ratio per tree
    "colsample_bytree": 0.8,    # Column sub-sampling ratio per tree
    "random_state": 42,         # Reproducibility
    "n_jobs": -1,               # Parallel threads
    "eval_metric": "logloss",   # Binary loss metric
    "use_label_encoder": False,
}

# Fixed seed for internal train/val split (separate from model random_state)
_SPLIT_SEED: int = 7

# Fraction of labelled data used for XGBoost training (rest = evaluation)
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
    X_train_xgb, X_test_xgb, y_train_xgb, y_test_xgb = train_test_split(
        X_test, y_test,
        train_size=_TRAIN_FRACTION,
        random_state=_SPLIT_SEED,
        stratify=y_test if len(np.unique(y_test)) > 1 else None,
    )
    logger.info(
        f"[{mission}] Fallback split -- X_train_xgb: {X_train_xgb.shape}, "
        f"X_test_xgb: {X_test_xgb.shape}  (anomaly ratio: {np.mean(y_test_xgb):.2%})"
    )
    return {
        "X_train": X_train_xgb,
        "X_test": X_test_xgb,
        "y_train": y_train_xgb,
        "y_test": y_test_xgb,
        "mission": mission,
    }


def load_engineered_data(mission: str, processed_dir: Optional[Path] = None) -> Dict[str, np.ndarray]:
    """
    Loads 2D engineered feature arrays from the pre-saved .npz archive and
    constructs a supervised train/test split from the labelled test window.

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

        X_train_xgb, X_test_xgb, y_train_xgb, y_test_xgb = train_test_split(
            X_2d, y_2d,
            train_size=_TRAIN_FRACTION,
            random_state=_SPLIT_SEED,
            stratify=stratify_arg,
        )

        logger.info(
            f"[{mission}] Supervised split -- "
            f"X_train_xgb: {X_train_xgb.shape} (anomaly ratio: {np.mean(y_train_xgb):.2%}), "
            f"X_test_xgb: {X_test_xgb.shape}  (anomaly ratio: {np.mean(y_test_xgb):.2%})"
        )
        return {
            "X_train": X_train_xgb,
            "X_test": X_test_xgb,
            "y_train": y_train_xgb,
            "y_test": y_test_xgb,
            "mission": mission,
        }

    except Exception as e:
        logger.warning(
            f"[{mission}] Could not read engineered dataset ({type(e).__name__}: {e}). "
            "Falling back to *_processed.npz ..."
        )
        return _load_processed_fallback(pdir, mission)


# ===========================================================================
# Model Building
# ===========================================================================

def build_xgboost(
    n_estimators: int = DEFAULT_PARAMS["n_estimators"],
    max_depth: int = DEFAULT_PARAMS["max_depth"],
    learning_rate: float = DEFAULT_PARAMS["learning_rate"],
    subsample: float = DEFAULT_PARAMS["subsample"],
    colsample_bytree: float = DEFAULT_PARAMS["colsample_bytree"],
    scale_pos_weight: Optional[float] = None,
    random_state: int = DEFAULT_PARAMS["random_state"],
    n_jobs: int = DEFAULT_PARAMS["n_jobs"],
) -> xgb.XGBClassifier:
    """
    Constructs and returns a configured XGBClassifier estimator.
    """
    logger.info(
        f"Building XGBClassifier: n_estimators={n_estimators}, "
        f"max_depth={max_depth}, learning_rate={learning_rate}, "
        f"scale_pos_weight={scale_pos_weight}, random_state={random_state}"
    )
    return xgb.XGBClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        subsample=subsample,
        colsample_bytree=colsample_bytree,
        scale_pos_weight=scale_pos_weight if scale_pos_weight is not None else 1.0,
        random_state=random_state,
        n_jobs=n_jobs,
        eval_metric="logloss",
    )


# ===========================================================================
# Model Training
# ===========================================================================

def train_model(
    model: xgb.XGBClassifier,
    X_train: np.ndarray,
    y_train: np.ndarray,
) -> Tuple[xgb.XGBClassifier, float]:
    """
    Fits the XGBoost classifier on labelled training data and records training time.
    Calculates dynamic scale_pos_weight if class imbalance is high.
    """
    num_neg = np.sum(y_train == 0)
    num_pos = np.sum(y_train == 1)
    if num_pos > 0 and num_neg > 0:
        spw = float(num_neg / num_pos)
        model.set_params(scale_pos_weight=spw)
        logger.info(f"Setting XGBoost scale_pos_weight dynamically to {spw:.2f}")

    logger.info(
        f"Training XGBoost on X_train: {X_train.shape} | "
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
    model: xgb.XGBClassifier,
    X_test: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Generates binary anomaly predictions and probability scores on the test set.
    """
    logger.info(f"Running inference on X_test: {X_test.shape} ...")
    t0 = time.perf_counter()

    y_pred = model.predict(X_test).astype(int)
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
    """
    logger.info(f"[{mission}] Computing evaluation metrics ...")

    accuracy  = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall    = recall_score(y_true, y_pred, zero_division=0)
    f1        = f1_score(y_true, y_pred, zero_division=0)
    cm        = confusion_matrix(y_true, y_pred)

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
        "model": "XGBoost",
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

def save_model(model: xgb.XGBClassifier, mission: str, output_dir: Optional[Path] = None) -> Path:
    """
    Serialises the trained XGBoost model to disk using pickle.
    """
    out_dir = Path(output_dir) if output_dir else _SAVED_MODELS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    model_path = out_dir / f"xgboost_{mission.lower()}.pkl"
    with open(model_path, "wb") as fh:
        pickle.dump(model, fh, protocol=pickle.HIGHEST_PROTOCOL)

    logger.info(f"[{mission}] Model saved -> {model_path} ({model_path.stat().st_size:,} bytes)")
    return model_path


def save_metrics(metrics: Dict[str, Any], mission: str, output_dir: Optional[Path] = None) -> Path:
    """
    Writes evaluation metrics dictionary to a human-readable JSON file.
    """
    out_dir = Path(output_dir) if output_dir else _REPORTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    metrics_path = out_dir / f"xgboost_{mission.lower()}_metrics.json"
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
        f"F1: {f1:.4f} | {auc_str}  (XGBoost)"
    )


def plot_confusion_matrix(
    metrics: Dict[str, Any],
    output_dir: Optional[Path] = None,
) -> Path:
    """
    Renders and saves a styled confusion matrix heatmap for the mission.
    """
    out_dir = Path(output_dir) if output_dir else _FIGURES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    mission = metrics["mission"]
    cm = np.array(metrics["confusion_matrix"])

    fig, ax = plt.subplots(figsize=(7, 6))
    fig.patch.set_facecolor("#1a1a2e")
    ax.set_facecolor("#16213e")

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
        f"XGBoost -- Confusion Matrix\n{mission} Spacecraft Telemetry",
        color="white", fontsize=14, fontweight="bold", pad=12,
    )
    ax.set_xlabel("Predicted Label", color="white", fontsize=11, labelpad=8)
    ax.set_ylabel("True Label", color="white", fontsize=11, labelpad=8)
    ax.tick_params(colors="white", labelsize=10)
    ax.xaxis.label.set_color("white")
    ax.yaxis.label.set_color("white")

    cbar = ax.collections[0].colorbar
    cbar.ax.tick_params(colors="white")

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
    out_path = out_dir / f"xgboost_{mission.lower()}_confusion_matrix.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    logger.info(f"[{mission}] Confusion matrix plot saved -> {out_path}")
    return out_path


def plot_feature_importance(
    model: xgb.XGBClassifier,
    mission: str,
    n_top: int = 30,
    output_dir: Optional[Path] = None,
) -> Path:
    """
    Renders and saves a horizontal bar chart of top-N most important features for XGBoost.
    """
    out_dir = Path(output_dir) if output_dir else _FIGURES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    importances = model.feature_importances_
    n_features  = len(importances)
    n_show      = min(n_top, n_features)

    sorted_idx = np.argsort(importances)[::-1][:n_show]
    top_names  = [f"F{i}" for i in sorted_idx]
    top_vals   = importances[sorted_idx]

    norm_vals = top_vals / (top_vals.max() + 1e-12)
    colours   = plt.cm.viridis(0.3 + 0.65 * norm_vals)

    fig, ax = plt.subplots(figsize=(10, max(5, n_show * 0.35)))
    fig.patch.set_facecolor("#0d0d1a")
    ax.set_facecolor("#12122a")

    bars = ax.barh(
        range(n_show), top_vals[::-1],
        color=colours[::-1], edgecolor="#2a2a4a", linewidth=0.6,
    )

    for bar, val in zip(bars, top_vals[::-1]):
        ax.text(
            bar.get_width() + top_vals.max() * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.4f}",
            va="center", ha="left", color="#e0e0f0", fontsize=7.5,
        )

    ax.set_yticks(range(n_show))
    ax.set_yticklabels(top_names[::-1], color="#e0e0f0", fontsize=8)
    ax.set_xlabel("Gain / Importance", color="#e0e0f0", fontsize=10, labelpad=8)
    ax.set_title(
        f"AEGIS -- XGBoost Feature Importance | {mission} Telemetry\n"
        f"Top {n_show} of {n_features} engineered features",
        color="#e0e0f0", fontsize=13, fontweight="bold", pad=12,
    )
    ax.tick_params(colors="#e0e0f0", labelsize=8)
    ax.spines[:].set_color("#2a2a4a")
    ax.grid(axis="x", color="#2a2a4a", lw=0.4, alpha=0.6)

    plt.tight_layout()
    out_path = out_dir / f"xgboost_{mission.lower()}_feature_importance.png"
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
    Generates a 3-panel anomaly visualisation plot for XGBoost predictions.
    """
    out_dir = Path(output_dir) if output_dir else _FIGURES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    n = min(len(y_true), max_timesteps)
    t = np.arange(n)
    signal = X_test[:n, 0]
    scores = anomaly_scores[:n]
    gt     = y_true[:n]
    pred   = y_pred[:n]

    threshold = 0.5

    fig = plt.figure(figsize=(16, 11), facecolor="#0d0d1a")
    gs = gridspec.GridSpec(3, 1, hspace=0.45, figure=fig)

    dark_bg   = "#12122a"
    grid_col  = "#2a2a4a"
    text_col  = "#e0e0f0"
    blue_sig  = "#4fc3f7"
    red_anom  = "#ef5350"
    green_gt  = "#66bb6a"
    orange_pr = "#ffa726"

    # Panel 1: Telemetry Signal
    ax1 = fig.add_subplot(gs[0])
    ax1.set_facecolor(dark_bg)
    ax1.plot(t, signal, color=blue_sig, lw=0.8, alpha=0.85, label="Telemetry Signal (F0)")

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
        f"AEGIS -- XGBoost Anomaly Detection | {mission} Telemetry",
        color=text_col, fontsize=13, fontweight="bold", pad=10,
    )
    ax1.set_ylabel("Signal Value", color=text_col, fontsize=10)
    ax1.tick_params(colors=text_col, labelsize=8)
    ax1.grid(color=grid_col, lw=0.4, alpha=0.6)
    ax1.spines[:].set_color(grid_col)
    ax1.legend(loc="upper right", fontsize=8, facecolor="#1a1a3e",
               labelcolor=text_col, framealpha=0.8)

    # Panel 2: Anomaly Probability Score
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor(dark_bg)
    ax2.plot(t, scores, color="#00acc1", lw=0.9, alpha=0.9, label="XGB Anomaly Probability")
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

    # Panel 3: Ground Truth vs Predicted Binary Labels
    ax3 = fig.add_subplot(gs[2])
    ax3.set_facecolor(dark_bg)
    ax3.step(t, gt,   where="post", color=green_gt,  lw=1.3, alpha=0.85, label="Ground Truth")
    ax3.step(t, pred, where="post", color=orange_pr, lw=1.0, alpha=0.75,
             linestyle="--", label="XGB Predicted")
    ax3.set_ylabel("Anomaly Label", color=text_col, fontsize=10)
    ax3.set_xlabel("Timestep", color=text_col, fontsize=10)
    ax3.set_yticks([0, 1])
    ax3.set_yticklabels(["Normal", "Anomaly"], color=text_col, fontsize=9)
    ax3.tick_params(colors=text_col, labelsize=8)
    ax3.grid(color=grid_col, lw=0.4, alpha=0.6)
    ax3.spines[:].set_color(grid_col)
    ax3.legend(loc="upper right", fontsize=8, facecolor="#1a1a3e",
               labelcolor=text_col, framealpha=0.8)

    caption = _metrics_summary_str(y_true[:n], y_pred[:n], anomaly_scores[:n])
    fig.text(0.5, 0.01, caption, ha="center", va="bottom",
             color="#aaaacc", fontsize=9, style="italic")

    out_path = out_dir / f"xgboost_{mission.lower()}_anomaly_visualization.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    logger.info(f"[{mission}] Anomaly visualisation saved -> {out_path}")
    return out_path


# ===========================================================================
# End-to-End Pipeline
# ===========================================================================

def run_xgboost_pipeline(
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
    Executes the complete XGBoost anomaly classification pipeline for one mission.
    """
    logger.info("=" * 60)
    logger.info(f"  AEGIS -- XGBoost Pipeline | Mission: {mission}")
    logger.info("=" * 60)

    effective_params = dict(DEFAULT_PARAMS)
    if params:
        effective_params.update(params)

    data    = load_engineered_data(mission, processed_dir=processed_dir)
    X_train = data["X_train"]
    X_test  = data["X_test"]
    y_train = data["y_train"]
    y_test  = data["y_test"]

    model = build_xgboost(
        n_estimators    = effective_params["n_estimators"],
        max_depth       = effective_params["max_depth"],
        learning_rate   = effective_params["learning_rate"],
        subsample       = effective_params["subsample"],
        colsample_bytree= effective_params["colsample_bytree"],
        random_state    = effective_params["random_state"],
        n_jobs          = effective_params["n_jobs"],
    )

    model, training_time = train_model(model, X_train, y_train)

    y_pred, anomaly_scores, inference_time = predict_anomalies(model, X_test)

    metrics = evaluate_predictions(
        y_true=y_test,
        y_pred=y_pred,
        anomaly_scores=anomaly_scores,
        training_time=training_time,
        inference_time=inference_time,
        mission=mission,
    )
    metrics["hyperparameters"] = {k: str(v) for k, v in effective_params.items()}

    model_path = save_model(model, mission, output_dir=models_dir)
    metrics["model_path"] = str(model_path)

    metrics_path = save_metrics(metrics, mission, output_dir=reports_dir)
    metrics["metrics_path"] = str(metrics_path)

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
    all_results: Dict[str, Any] = {}

    for mission_name in ["MSL", "SMAP"]:
        try:
            result = run_xgboost_pipeline(
                mission=mission_name,
            )

            all_results[mission_name] = result

            print(f"\n{'-' * 55}")
            print(f"  {mission_name} -- XGBoost Results")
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

    if all_results:
        combined_path = _REPORTS_DIR / "xgboost_all_missions_summary.json"
        _REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        with open(combined_path, "w", encoding="utf-8") as fh:
            json.dump(all_results, fh, indent=4)
        logger.info(f"Combined results saved -> {combined_path}")
