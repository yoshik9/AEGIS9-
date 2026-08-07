"""
AEGIS ML Module — Exploratory Data Analysis (EDA)
==================================================
Performs automated statistical analysis and visualization of NASA MSL and SMAP 
spacecraft telemetry time series data. Exports figures to reports/generated/figures.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from ml.preprocessing.data_loader import NASATelemetryLoader, TelemetryDataset

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("TelemetryEDA")

# Set plotting aesthetic defaults
plt.style.use("seaborn-v0_8-darkgrid" if "seaborn-v0_8-darkgrid" in plt.style.available else "default")
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#cccccc"
plt.rcParams["axes.linewidth"] = 0.8


class TelemetryEDA:
    """
    Exploratory Data Analysis suite for multivariate spacecraft telemetry time-series datasets.
    """

    def __init__(self, output_dir: Optional[str | Path] = None):
        """
        Initialize EDA generator with target figures output directory.
        """
        if output_dir is None:
            base_dir = Path(__file__).resolve().parents[2]
            self.output_dir = base_dir / "reports" / "generated" / "figures"
        else:
            self.output_dir = Path(output_dir)

        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"TelemetryEDA initialized. Figures directory: {self.output_dir}")

    def compute_statistical_summary(self, dataset: TelemetryDataset) -> pd.DataFrame:
        """
        Calculates comprehensive summary statistics across all features in X_train and X_test.

        Args:
            dataset: TelemetryDataset instance.

        Returns:
            DataFrame containing feature-level mean, std, min, quantiles, max, skewness, kurtosis, missing values.
        """
        logger.info(f"Computing statistical summary for {dataset.mission} dataset...")
        
        # Combine train & test features for holistic statistical overview
        X_all = np.vstack([dataset.X_train, dataset.X_test])
        num_features = X_all.shape[1]

        stats_list = []
        for col_idx in range(num_features):
            series = X_all[:, col_idx]
            nan_count = int(np.isnan(series).sum())
            mean_val = float(np.nanmean(series))
            std_val = float(np.nanstd(series))
            min_val = float(np.nanmin(series))
            q25_val = float(np.nanpercentile(series, 25))
            median_val = float(np.nanmedian(series))
            q75_val = float(np.nanpercentile(series, 75))
            max_val = float(np.nanmax(series))
            
            # Skewness & Kurtosis calculation
            variance = float(np.nanvar(series))
            if variance > 1e-9:
                skew_val = float(np.nanmean((series - mean_val) ** 3) / (std_val ** 3))
                kurt_val = float(np.nanmean((series - mean_val) ** 4) / (std_val ** 4) - 3)
            else:
                skew_val = 0.0
                kurt_val = 0.0

            stats_list.append({
                "feature_idx": col_idx,
                "mean": round(mean_val, 4),
                "std": round(std_val, 4),
                "min": round(min_val, 4),
                "25%": round(q25_val, 4),
                "median": round(median_val, 4),
                "75%": round(q75_val, 4),
                "max": round(max_val, 4),
                "skewness": round(skew_val, 4),
                "kurtosis": round(kurt_val, 4),
                "missing_count": nan_count,
            })

        df_stats = pd.DataFrame(stats_list)
        logger.info(f"Statistical summary generated for {dataset.mission} ({num_features} features).")
        return df_stats

    def plot_telemetry_overview(self, dataset: TelemetryDataset, max_features: int = 5) -> Path:
        """
        Plots multi-channel time-series telemetry lines with shaded ground-truth anomaly intervals.

        Args:
            dataset: TelemetryDataset object.
            max_features: Maximum number of features to render in stacked subplots.

        Returns:
            Saved image filepath.
        """
        logger.info(f"Plotting telemetry overview for {dataset.mission}...")
        n_features = min(dataset.num_features, max_features)
        fig, axes = plt.subplots(n_features, 1, figsize=(14, 2.5 * n_features), sharex=True)

        if n_features == 1:
            axes = [axes]

        timesteps = np.arange(len(dataset.y_test))
        anomalies = dataset.y_test == 1

        for i in range(n_features):
            ax = axes[i]
            signal = dataset.X_test[:len(timesteps), i]
            ax.plot(timesteps, signal, color="#1f77b4", linewidth=1.2, label=f"Feature {i} (Telemetry)")
            ax.fill_between(timesteps, ax.get_ylim()[0], ax.get_ylim()[1], where=anomalies, 
                            color="#d62728", alpha=0.25, label="Ground Truth Anomaly" if i == 0 else "")
            ax.set_ylabel(f"Feat {i}", fontsize=10, fontweight="semibold")
            ax.grid(True, linestyle="--", alpha=0.5)

        axes[0].set_title(f"AEGIS Observability — {dataset.mission} Telemetry & Anomaly Labels Overview", fontsize=13, fontweight="bold", pad=12)
        axes[-1].set_xlabel("Time Step (Index)", fontsize=11, labelpad=8)
        axes[0].legend(loc="upper right", frameon=True)

        plt.tight_layout()
        output_path = self.output_dir / f"{dataset.mission.lower()}_telemetry_overview.png"
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close(fig)

        logger.info(f"Saved telemetry overview plot to {output_path}")
        return output_path

    def plot_correlation_matrix(self, dataset: TelemetryDataset, max_features: int = 15) -> Path:
        """
        Plots feature correlation heatmap for spacecraft telemetry signals.

        Args:
            dataset: TelemetryDataset instance.
            max_features: Upper cap on number of features to compute correlation matrix for.

        Returns:
            Saved heatmap filepath.
        """
        logger.info(f"Generating feature correlation matrix heatmap for {dataset.mission}...")
        n_features = min(dataset.num_features, max_features)
        X_sub = dataset.X_train[:, :n_features]
        df_corr = pd.DataFrame(X_sub, columns=[f"F_{i}" for i in range(n_features)]).corr()

        fig, ax = plt.subplots(figsize=(10, 8))
        sns.heatmap(df_corr, annot=n_features <= 10, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, ax=ax, cbar=True)
        ax.set_title(f"AEGIS ML — {dataset.mission} Telemetry Feature Correlation Matrix", fontsize=13, fontweight="bold", pad=12)

        plt.tight_layout()
        output_path = self.output_dir / f"{dataset.mission.lower()}_correlation_matrix.png"
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close(fig)

        logger.info(f"Saved correlation heatmap to {output_path}")
        return output_path

    def plot_anomaly_distributions(self, dataset: TelemetryDataset, feature_indices: Optional[List[int]] = None) -> Path:
        """
        Plots distribution comparisons (KDE & boxplots) between normal and anomalous telemetry readings.

        Args:
            dataset: TelemetryDataset object.
            feature_indices: Indices of specific features to compare.

        Returns:
            Saved distribution plot filepath.
        """
        logger.info(f"Plotting anomaly distribution comparisons for {dataset.mission}...")
        if feature_indices is None:
            feature_indices = list(range(min(4, dataset.num_features)))

        num_plots = len(feature_indices)
        fig, axes = plt.subplots(num_plots, 2, figsize=(12, 3 * num_plots))
        if num_plots == 1:
            axes = np.expand_dims(axes, axis=0)

        y_test = dataset.y_test[:len(dataset.X_test)]
        normal_mask = y_test == 0
        anomaly_mask = y_test == 1

        for idx, feat_idx in enumerate(feature_indices):
            signal_norm = dataset.X_test[normal_mask, feat_idx]
            signal_anom = dataset.X_test[anomaly_mask, feat_idx]

            # Subplot 1: Distribution KDE / Histogram
            ax_dist = axes[idx, 0]
            sns.histplot(signal_norm, ax=ax_dist, color="#2ca02c", label="Normal", kde=True, stat="density", alpha=0.4)
            if len(signal_anom) > 0:
                sns.histplot(signal_anom, ax=ax_dist, color="#d62728", label="Anomalous", kde=True, stat="density", alpha=0.6)
            ax_dist.set_title(f"Feature {feat_idx} Density Distribution", fontsize=10, fontweight="semibold")
            ax_dist.legend(loc="upper right")

            # Subplot 2: Boxplot comparison
            ax_box = axes[idx, 1]
            data_to_plot = [signal_norm]
            labels = ["Normal"]
            if len(signal_anom) > 0:
                data_to_plot.append(signal_anom)
                labels.append("Anomalous")

            ax_box.boxplot(data_to_plot, tick_labels=labels, patch_artist=True,
                           boxprops=dict(facecolor="#e0e0e0", color="#333333"),
                           medianprops=dict(color="#d62728", linewidth=1.5))
            ax_box.set_title(f"Feature {feat_idx} Anomaly Value Spread", fontsize=10, fontweight="semibold")

        fig.suptitle(f"AEGIS ML — {dataset.mission} Normal vs. Anomalous Signal Distributions", fontsize=13, fontweight="bold", y=1.02)
        plt.tight_layout()

        output_path = self.output_dir / f"{dataset.mission.lower()}_anomaly_distributions.png"
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close(fig)

        logger.info(f"Saved distribution plot to {output_path}")
        return output_path

    def run_full_eda(self, dataset: TelemetryDataset) -> Dict[str, Any]:
        """
        Executes complete automated EDA workflow for a given TelemetryDataset.

        Returns:
            Dictionary of statistical summary and generated artifact paths.
        """
        logger.info(f"--- Running full EDA for {dataset.mission} ---")
        summary_df = self.compute_statistical_summary(dataset)
        overview_plot = self.plot_telemetry_overview(dataset)
        corr_plot = self.plot_correlation_matrix(dataset)
        dist_plot = self.plot_anomaly_distributions(dataset)

        return {
            "mission": dataset.mission,
            "statistical_summary": summary_df,
            "figures": {
                "telemetry_overview": str(overview_plot),
                "correlation_matrix": str(corr_plot),
                "anomaly_distributions": str(dist_plot),
            }
        }


if __name__ == "__main__":
    loader = NASATelemetryLoader()
    eda = TelemetryEDA()
    
    for mission_name in ["MSL", "SMAP"]:
        try:
            ds = loader.load_spacecraft_data(mission_name)
            results = eda.run_full_eda(ds)
            print(f"\n{mission_name} EDA Completed Successfully:")
            print(results["statistical_summary"].head())
        except Exception as err:
            logger.error(f"Failed EDA run for {mission_name}: {err}", exc_info=True)
