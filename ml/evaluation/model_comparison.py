"""
AEGIS ML Module — Model Comparison & Selection
================================================
Aggregates evaluation results across all trained models (Isolation Forest,
Random Forest, XGBoost) on NASA spacecraft telemetry datasets (MSL, SMAP).

Key Responsibilities:
    1. Generate detailed comparison tables (Markdown & JSON reports)
    2. Generate comparison graphs (Bar charts, ROC curves, F1 vs Latency, Confusion matrices, Rankings)
    3. Programmatically rank models using a multi-metric composite score weighted for aerospace safety
    4. Select and persist the best overall trained model to saved_models/best_model.pkl + metadata

Usage (standalone):
    python -m ml.evaluation.model_comparison
"""

import json
import logging
import pickle
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np

try:
    import seaborn as sns
except ImportError:
    sns = None

from sklearn.metrics import roc_curve
from sklearn.model_selection import train_test_split

from ml.evaluation.evaluation import (
    ModelEvaluator,
    evaluate_all_trained_models,
    load_model,
    load_test_dataset,
)

# ---------------------------------------------------------------------------
# Logging & Setup
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("AEGIS_ModelComparator")

_BASE_DIR = Path(__file__).resolve().parents[2]
_SAVED_MODELS_DIR = _BASE_DIR / "saved_models"
_PROCESSED_DIR = _BASE_DIR / "datasets" / "processed"
_REPORTS_DIR = _BASE_DIR / "reports" / "generated"
_FIGURES_DIR = _REPORTS_DIR / "figures"
_SPLIT_SEED = 42

plt.style.use(
    "seaborn-v0_8-darkgrid"
    if "seaborn-v0_8-darkgrid" in plt.style.available
    else "default"
)
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#cccccc"
plt.rcParams["axes.linewidth"] = 0.8


# ===========================================================================
# ModelComparator Class
# ===========================================================================

class ModelComparator:
    """
    Handles comparison, visualization, ranking, and selection of trained models.
    """

    def __init__(
        self,
        reports_dir: Optional[Path] = None,
        figures_dir: Optional[Path] = None,
        saved_models_dir: Optional[Path] = None,
    ) -> None:
        self.reports_dir = Path(reports_dir) if reports_dir else _REPORTS_DIR
        self.figures_dir = Path(figures_dir) if figures_dir else _FIGURES_DIR
        self.saved_models_dir = Path(saved_models_dir) if saved_models_dir else _SAVED_MODELS_DIR

        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.figures_dir.mkdir(parents=True, exist_ok=True)

    # -----------------------------------------------------------------------
    # Ranking System
    # -----------------------------------------------------------------------

    @staticmethod
    def calculate_composite_score(metrics: Dict[str, Any]) -> float:
        """
        Calculates a composite score tailored for spacecraft telemetry anomaly detection.

        Weights:
            - F1-Score (45%): Core balance between precision and recall under extreme class imbalance.
            - ROC-AUC (25%): Discrimination ability across decision thresholds.
            - Recall (20%): Crucial in safety-critical space operations to detect true anomalies.
            - Inference Efficiency (10%): Throughput score scaled logarithmically.
        """
        f1 = metrics.get("f1_score", 0.0) or 0.0
        roc_auc = metrics.get("roc_auc", 0.0) or 0.0
        rec = metrics.get("recall", 0.0) or 0.0

        throughput = metrics.get("throughput_samples_per_sec", 0.0) or 0.0
        if throughput > 0:
            eff_score = min(1.0, max(0.0, np.log10(throughput) / 6.0))
        else:
            eff_score = 0.0

        score = (0.45 * f1) + (0.25 * roc_auc) + (0.20 * rec) + (0.10 * eff_score)
        return float(round(score, 6))

    def rank_models(self, results: Dict[Tuple[str, str], Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Ranks all evaluated model-mission pairs based on composite score.
        """
        ranked_list = []
        for (model_name, mission), metrics in results.items():
            comp_score = self.calculate_composite_score(metrics)
            item = dict(metrics)
            item["composite_score"] = comp_score
            ranked_list.append(item)

        ranked_list.sort(key=lambda x: x["composite_score"], reverse=True)

        for rank, item in enumerate(ranked_list, start=1):
            item["rank"] = rank

        return ranked_list

    # -----------------------------------------------------------------------
    # Report & Table Generation
    # -----------------------------------------------------------------------

    def generate_comparison_tables(self, ranked_results: List[Dict[str, Any]]) -> Tuple[Path, Path]:
        """
        Generates Markdown comparison report and JSON summary report.
        """
        # Save JSON summary
        json_path = self.reports_dir / "model_comparison_summary.json"
        summary_payload = {
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_models_evaluated": len(ranked_results),
            "rankings": ranked_results,
        }
        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump(summary_payload, fh, indent=4)
        logger.info(f"Saved comparison JSON summary -> {json_path}")

        # Build Markdown report
        md_lines = [
            "# AEGIS Telemetry Anomaly Detection — Model Comparison & Evaluation Report",
            "",
            f"**Generated At:** `{summary_payload['generated_at']}`  ",
            f"**Evaluated Models:** `{len(ranked_results)}`",
            "",
            "## 1. Overall Model Rankings",
            "",
            "| Rank | Mission | Model | F1-Score | ROC-AUC | Precision | Recall | Accuracy | Inference Time (s) | Throughput (samples/s) | Composite Score |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]

        for item in ranked_results:
            acc_str = f"{item.get('accuracy', 0.0):.4f}" if item.get('accuracy') is not None else "N/A"
            roc_str = f"{item.get('roc_auc', 0.0):.4f}" if item.get('roc_auc') is not None else "N/A"
            tp_str = f"{item.get('throughput_samples_per_sec', 0.0):,.1f}" if item.get('throughput_samples_per_sec') else "N/A"
            inf_str = f"{item.get('inference_time_sec', 0.0):.5f}"

            md_lines.append(
                f"| **#{item['rank']}** | {item['mission']} | **{item['model']}** | "
                f"`{item['f1_score']:.4f}` | `{roc_str}` | `{item['precision']:.4f}` | "
                f"`{item['recall']:.4f}` | `{acc_str}` | `{inf_str}` | `{tp_str}` | **`{item['composite_score']:.4f}`** |"
            )

        # Per-mission breakdowns
        missions = sorted(list(set(item["mission"] for item in ranked_results)))
        for mission in missions:
            mission_models = [item for item in ranked_results if item["mission"] == mission]
            md_lines.extend([
                "",
                f"## 2. Mission Performance Breakdown: {mission}",
                "",
                "| Model | F1-Score | Precision | Recall | ROC-AUC | Training Time (s) | Inference Time (s) | Composite Score |",
                "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
            ])
            for m in mission_models:
                roc_val = f"{m.get('roc_auc', 0.0):.4f}" if m.get('roc_auc') is not None else "N/A"
                md_lines.append(
                    f"| **{m['model']}** | `{m['f1_score']:.4f}` | `{m['precision']:.4f}` | `{m['recall']:.4f}` | "
                    f"`{roc_val}` | `{m['training_time_sec']:.3f}` | `{m['inference_time_sec']:.5f}` | `{m['composite_score']:.4f}` |"
                )

        # Evaluation Method Details
        md_lines.extend([
            "",
            "## 3. Telemetry Anomaly Detection Selection Methodology",
            "",
            "The best model for AEGIS telemetry monitoring is selected using a weighted composite score:",
            "- **F1-Score (45%)**: Ensures optimal harmonic balance between false alarms and missed anomalies under severe label imbalance.",
            "- **ROC-AUC (25%)**: Measures threshold-agnostic anomaly score separation capability.",
            "- **Recall (20%)**: Emphasizes safety by penalizing undetected spacecraft anomalies.",
            "- **Inference Efficiency (10%)**: Rewards real-time streaming capability on mission control infrastructure.",
            "",
            f"**Best Overall Selected Model:** `{ranked_results[0]['model']}` on `{ranked_results[0]['mission']}` dataset with Composite Score **`{ranked_results[0]['composite_score']:.4f}`**.",
        ])

        md_path = self.reports_dir / "model_comparison_report.md"
        with open(md_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(md_lines))

        logger.info(f"Saved comparison Markdown report -> {md_path}")
        return md_path, json_path

    # -----------------------------------------------------------------------
    # Comparison Visualizations
    # -----------------------------------------------------------------------

    def generate_comparison_plots(self, ranked_results: List[Dict[str, Any]]) -> List[Path]:
        """
        Generates publication-quality figures for model performance comparison.
        """
        created_figures = []

        # 1. Performance Metrics Bar Chart Comparison
        fig1_path = self._plot_performance_metrics_bar_chart(ranked_results)
        created_figures.append(fig1_path)

        # 2. Multi-Model ROC Curves
        fig2_path = self._plot_roc_curves_comparison(ranked_results)
        created_figures.append(fig2_path)

        # 3. F1 vs Inference Time Efficiency Trade-off
        fig3_path = self._plot_f1_vs_inference_time(ranked_results)
        created_figures.append(fig3_path)

        # 4. Side-by-Side Confusion Matrices
        fig4_path = self._plot_confusion_matrices(ranked_results)
        created_figures.append(fig4_path)

        # 5. Composite Score Model Rankings
        fig5_path = self._plot_model_rankings(ranked_results)
        created_figures.append(fig5_path)

        return created_figures

    def _plot_performance_metrics_bar_chart(self, ranked_results: List[Dict[str, Any]]) -> Path:
        """Plot 1: Grouped bar chart comparing F1, Precision, Recall, Accuracy, ROC-AUC across models."""
        fig, ax = plt.subplots(figsize=(12, 6), dpi=300)

        labels = [f"{item['model']}\n({item['mission']})" for item in ranked_results]
        x = np.arange(len(labels))
        width = 0.15

        f1_vals = [item.get("f1_score", 0.0) or 0.0 for item in ranked_results]
        prec_vals = [item.get("precision", 0.0) or 0.0 for item in ranked_results]
        rec_vals = [item.get("recall", 0.0) or 0.0 for item in ranked_results]
        roc_vals = [item.get("roc_auc", 0.0) or 0.0 for item in ranked_results]
        acc_vals = [item.get("accuracy", 0.0) or 0.0 for item in ranked_results]

        ax.bar(x - 2 * width, f1_vals, width, label="F1-Score", color="#2ca02c")
        ax.bar(x - width, prec_vals, width, label="Precision", color="#1f77b4")
        ax.bar(x, rec_vals, width, label="Recall", color="#ff7f0e")
        ax.bar(x + width, roc_vals, width, label="ROC-AUC", color="#9467bd")
        ax.bar(x + 2 * width, acc_vals, width, label="Accuracy", color="#8c564b")

        ax.set_title("AEGIS Telemetry Anomaly Detection — Model Metric Comparison", fontsize=14, fontweight="bold", pad=15)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=10)
        ax.set_ylabel("Score [0.0 - 1.0]", fontsize=11)
        ax.set_ylim(0, 1.08)
        ax.legend(loc="upper right", frameon=True)
        ax.grid(True, linestyle="--", alpha=0.5)

        fig.tight_layout()
        out_path = self.figures_dir / "model_performance_comparison.png"
        fig.savefig(out_path)
        plt.close(fig)
        logger.info(f"Saved figure -> {out_path}")
        return out_path

    def _plot_roc_curves_comparison(self, ranked_results: List[Dict[str, Any]]) -> Path:
        """Plot 2: Combined ROC curves comparison for MSL and SMAP."""
        fig, axes = plt.subplots(1, 2, figsize=(14, 6), dpi=300)

        missions = ["MSL", "SMAP"]
        colors = {"IsolationForest": "#d62728", "RandomForest": "#1f77b4", "XGBoost": "#2ca02c"}

        for idx, mission in enumerate(missions):
            ax = axes[idx]
            ax.plot([0, 1], [0, 1], "k--", alpha=0.6, label="Random Chance")

            try:
                dataset = load_test_dataset(mission)
                X_test, y_test = dataset["X_test"], dataset["y_test"]

                mission_items = [item for item in ranked_results if item["mission"] == mission]
                for item in mission_items:
                    model_name = item["model"]
                    model_path = item.get("model_path")
                    if not model_path or not Path(model_path).exists():
                        continue

                    model = load_model(Path(model_path))

                    if model_name in ("RandomForest", "XGBoost"):
                        _, X_eval, _, y_eval = train_test_split(
                            X_test, y_test, test_size=0.5, random_state=_SPLIT_SEED, stratify=y_test
                        )
                        eval_X, eval_y = X_eval, y_eval
                    else:
                        eval_X, eval_y = X_test, y_test

                    if hasattr(model, "predict_proba"):
                        scores = model.predict_proba(eval_X)[:, 1]
                    elif hasattr(model, "decision_function"):
                        scores = -model.decision_function(eval_X)
                    else:
                        continue

                    fpr, tpr, _ = roc_curve(eval_y, scores)
                    auc_val = item.get("roc_auc", 0.0) or 0.0
                    ax.plot(fpr, tpr, color=colors.get(model_name, "#333333"), lw=2, label=f"{model_name} (AUC={auc_val:.3f})")

            except Exception as err:
                logger.warning(f"Could not compute ROC curve plot for {mission}: {err}")

            ax.set_title(f"ROC Curves — {mission} Telemetry", fontsize=12, fontweight="bold")
            ax.set_xlabel("False Positive Rate", fontsize=10)
            ax.set_ylabel("True Positive Rate", fontsize=10)
            ax.legend(loc="lower right", frameon=True)
            ax.grid(True, linestyle="--", alpha=0.5)

        fig.tight_layout()
        out_path = self.figures_dir / "roc_curves_comparison.png"
        fig.savefig(out_path)
        plt.close(fig)
        logger.info(f"Saved figure -> {out_path}")
        return out_path

    def _plot_f1_vs_inference_time(self, ranked_results: List[Dict[str, Any]]) -> Path:
        """Plot 3: Scatter plot of F1-Score vs. Inference Time / Throughput."""
        fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

        colors = {"IsolationForest": "#d62728", "RandomForest": "#1f77b4", "XGBoost": "#2ca02c"}
        markers = {"MSL": "o", "SMAP": "s"}

        for item in ranked_results:
            model_name = item["model"]
            mission = item["mission"]
            f1 = item.get("f1_score", 0.0) or 0.0
            inf_time = item.get("inference_time_sec", 0.0) or 0.001

            ax.scatter(
                inf_time,
                f1,
                s=200,
                color=colors.get(model_name, "#333333"),
                marker=markers.get(mission, "o"),
                edgecolor="black",
                alpha=0.85,
                label=f"{model_name} ({mission})",
            )
            ax.annotate(
                f" {model_name} ({mission})\n F1={f1:.3f}",
                (inf_time, f1),
                textcoords="offset points",
                xytext=(8, -5),
                ha="left",
                fontsize=9,
                fontweight="semibold",
            )

        ax.set_xscale("log")
        ax.set_title("Detection Performance vs. Latency Trade-off", fontsize=13, fontweight="bold", pad=15)
        ax.set_xlabel("Inference Latency (Seconds, Log Scale)", fontsize=11)
        ax.set_ylabel("F1-Score", fontsize=11)
        ax.set_ylim(-0.05, 1.05)
        ax.grid(True, which="both", linestyle="--", alpha=0.5)

        fig.tight_layout()
        out_path = self.figures_dir / "f1_vs_inference_time.png"
        fig.savefig(out_path)
        plt.close(fig)
        logger.info(f"Saved figure -> {out_path}")
        return out_path

    def _plot_confusion_matrices(self, ranked_results: List[Dict[str, Any]]) -> Path:
        """Plot 4: Grid of confusion matrices side-by-side."""
        num_models = len(ranked_results)
        cols = 3
        rows = (num_models + cols - 1) // cols

        fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 3.5 * rows), dpi=300)
        axes = np.atleast_1d(axes).flatten()

        for idx, item in enumerate(ranked_results):
            ax = axes[idx]
            cm = np.array(item.get("confusion_matrix", [[0, 0], [0, 0]]))
            title = f"{item['model']} ({item['mission']})\nF1: {item['f1_score']:.3f}"

            if sns is not None:
                sns.heatmap(
                    cm,
                    annot=True,
                    fmt="d",
                    cmap="Blues",
                    cbar=False,
                    ax=ax,
                    xticklabels=["Normal", "Anomaly"],
                    yticklabels=["Normal", "Anomaly"],
                )
            else:
                ax.imshow(cm, cmap="Blues")
                for i in range(2):
                    for j in range(2):
                        ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="black")

            ax.set_title(title, fontsize=11, fontweight="bold")
            ax.set_xlabel("Predicted")
            ax.set_ylabel("Actual")

        # Hide any unused subplots
        for idx in range(num_models, len(axes)):
            axes[idx].axis("off")

        fig.tight_layout()
        out_path = self.figures_dir / "confusion_matrices_comparison.png"
        fig.savefig(out_path)
        plt.close(fig)
        logger.info(f"Saved figure -> {out_path}")
        return out_path

    def _plot_model_rankings(self, ranked_results: List[Dict[str, Any]]) -> Path:
        """Plot 5: Horizontal bar chart of Composite Scores."""
        fig, ax = plt.subplots(figsize=(10, 5), dpi=300)

        names = [f"#{item['rank']} {item['model']} ({item['mission']})" for item in reversed(ranked_results)]
        scores = [item["composite_score"] for item in reversed(ranked_results)]

        colors = ["#2ca02c" if i == len(scores) - 1 else "#1f77b4" for i in range(len(scores))]

        bars = ax.barh(names, scores, color=colors, height=0.55)
        for bar in bars:
            val = bar.get_width()
            ax.text(
                val + 0.01,
                bar.get_y() + bar.get_height() / 2.0,
                f"{val:.4f}",
                va="center",
                ha="left",
                fontsize=10,
                fontweight="bold",
            )

        ax.set_title("AEGIS Telemetry Anomaly Detection — Final Model Rankings", fontsize=13, fontweight="bold", pad=15)
        ax.set_xlabel("Composite Performance Score [0.0 - 1.0]", fontsize=11)
        ax.set_xlim(0, 1.12)
        ax.grid(True, linestyle="--", alpha=0.5)

        fig.tight_layout()
        out_path = self.figures_dir / "model_rankings.png"
        fig.savefig(out_path)
        plt.close(fig)
        logger.info(f"Saved figure -> {out_path}")
        return out_path

    # -----------------------------------------------------------------------
    # Best Model Selection & Saving
    # -----------------------------------------------------------------------

    def select_and_save_best_model(self, ranked_results: List[Dict[str, Any]]) -> Tuple[Path, Path]:
        """
        Persists the top-ranked trained model to saved_models/best_model.pkl along with metadata JSON.
        """
        if not ranked_results:
            raise ValueError("No ranked models available for selection.")

        best_item = ranked_results[0]
        source_path = best_item.get("model_path")

        if not source_path or not Path(source_path).exists():
            # Fallback: search by model name and mission
            fname_search = f"{best_item['model'].lower().replace(' ', '_')}_{best_item['mission'].lower()}.pkl"
            source_path = self.saved_models_dir / fname_search

        source_path = Path(source_path)
        if not source_path.exists():
            raise FileNotFoundError(f"Source model file for best model not found at {source_path}")

        # Copy model pickle to best_model.pkl
        best_model_path = self.saved_models_dir / "best_model.pkl"
        shutil.copy2(source_path, best_model_path)
        logger.info(f"Saved top model ({best_item['model']} on {best_item['mission']}) to -> {best_model_path}")

        # Save metadata JSON
        meta_path = self.saved_models_dir / "best_model_metadata.json"
        metadata = {
            "selected_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "model_name": best_item["model"],
            "mission": best_item["mission"],
            "composite_score": best_item["composite_score"],
            "accuracy": best_item.get("accuracy"),
            "precision": best_item.get("precision"),
            "recall": best_item.get("recall"),
            "f1_score": best_item.get("f1_score"),
            "roc_auc": best_item.get("roc_auc"),
            "inference_time_sec": best_item.get("inference_time_sec"),
            "throughput_samples_per_sec": best_item.get("throughput_samples_per_sec"),
            "source_model_file": str(source_path),
            "best_model_file": str(best_model_path),
        }

        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(metadata, fh, indent=4)

        logger.info(f"Saved best model metadata to -> {meta_path}")
        return best_model_path, meta_path


# ===========================================================================
# Full Comparison Pipeline Entrypoint
# ===========================================================================

def run_full_comparison_pipeline() -> Dict[str, Any]:
    """
    Executes the entire model evaluation, comparison, plotting, ranking, and selection workflow.
    """
    logger.info("Executing full AEGIS Model Evaluation & Comparison Pipeline ...")

    # Step 1: Benchmark all models
    evaluation_results = evaluate_all_trained_models()

    if not evaluation_results:
        logger.error("No models were evaluated. Pipeline aborted.")
        return {}

    # Step 2: Rank models
    comparator = ModelComparator()
    ranked_results = comparator.rank_models(evaluation_results)

    # Step 3: Generate comparison Markdown & JSON tables
    md_path, json_path = comparator.generate_comparison_tables(ranked_results)

    # Step 4: Generate comparison plots
    figures = comparator.generate_comparison_plots(ranked_results)

    # Step 5: Save best trained model
    best_model_path, meta_path = comparator.select_and_save_best_model(ranked_results)

    pipeline_output = {
        "status": "SUCCESS",
        "models_evaluated": len(ranked_results),
        "best_model": ranked_results[0],
        "report_markdown": str(md_path),
        "report_json": str(json_path),
        "figures_generated": [str(f) for f in figures],
        "best_model_path": str(best_model_path),
        "best_model_metadata_path": str(meta_path),
    }

    logger.info("AEGIS Model Evaluation & Comparison Pipeline completed successfully!")
    return pipeline_output


if __name__ == "__main__":
    run_full_comparison_pipeline()
