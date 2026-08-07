"""
AEGIS ML Module — NASA Telemetry Data Loader
==============================================
Modular loader for NASA MSL and SMAP multivariate telemetry time-series datasets.
Ingests train/test numpy arrays and labeled anomaly metadata into structured data objects.
"""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple, Optional, Any
import numpy as np
import pandas as pd

logger = logging.getLogger("NASATelemetryLoader")


@dataclass
class TelemetryDataset:
    """
    Dataclass representing loaded telemetry features, targets, and metadata for a mission.
    """
    mission: str
    X_train: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    num_features: int
    metadata: pd.DataFrame

    def summary(self) -> Dict[str, Any]:
        """Returns a concise summary dictionary of dataset dimensions and anomaly ratios."""
        anomaly_count = int(np.sum(self.y_test == 1))
        anomaly_ratio = float(anomaly_count / len(self.y_test)) if len(self.y_test) > 0 else 0.0
        return {
            "mission": self.mission,
            "X_train_shape": self.X_train.shape,
            "X_test_shape": self.X_test.shape,
            "y_test_shape": self.y_test.shape,
            "num_features": self.num_features,
            "total_test_timesteps": len(self.y_test),
            "anomaly_timesteps": anomaly_count,
            "anomaly_ratio_pct": round(anomaly_ratio * 100, 2),
        }


class NASATelemetryLoader:
    """
    Data Loader for NASA MSL and SMAP multivariate spacecraft telemetry.
    """

    def __init__(self, data_dir: str | Path | None = None):
        """
        Initialize data loader with root raw directory.
        """
        if data_dir is None:
            base_dir = Path(__file__).resolve().parents[2]
            self.data_dir = base_dir / "datasets" / "raw" / "nasa_telemetry"
        else:
            self.data_dir = Path(data_dir)

        self.metadata_path = self.data_dir / "labeled_anomalies.csv"

    def load_metadata(self) -> pd.DataFrame:
        """
        Loads and cleans the `labeled_anomalies.csv` metadata DataFrame.
        """
        if not self.metadata_path.exists():
            raise FileNotFoundError(f"Metadata file not found at {self.metadata_path}. Please run dataset_downloader first.")

        df = pd.read_csv(self.metadata_path)
        logger.info(f"Loaded labeled anomalies metadata: {len(df)} channels listed across spacecraft.")
        return df

    def load_spacecraft_data(self, mission: str = "MSL") -> TelemetryDataset:
        """
        Loads train/test numpy arrays and ground truth test labels for a specified mission ("MSL" or "SMAP").

        Args:
            mission: Spacecraft identifier ("MSL" or "SMAP").

        Returns:
            TelemetryDataset object containing X_train, X_test, y_test, features count, and metadata.
        """
        mission = mission.upper()
        if mission not in ("MSL", "SMAP"):
            raise ValueError(f"Invalid mission '{mission}'. Must be 'MSL' or 'SMAP'.")

        train_file = self.data_dir / f"{mission}_train.npy"
        test_file = self.data_dir / f"{mission}_test.npy"
        label_file = self.data_dir / f"{mission}_test_label.npy"

        for fpath in (train_file, test_file, label_file):
            if not fpath.exists():
                raise FileNotFoundError(f"Required telemetry array not found at {fpath}. Run downloader first.")

        logger.info(f"Loading {mission} spacecraft telemetry numpy arrays...")
        X_train = np.load(train_file)
        X_test = np.load(test_file)
        y_test = np.load(label_file)

        # Handle 1D label array vs 2D array
        if y_test.ndim > 1:
            y_test = y_test.flatten()

        metadata_df = self.load_metadata()
        mission_meta = metadata_df[metadata_df["spacecraft"] == mission].copy()

        num_features = X_train.shape[1] if X_train.ndim > 1 else 1

        logger.info(f"{mission} dataset loaded successfully:")
        logger.info(f"  X_train shape: {X_train.shape}")
        logger.info(f"  X_test shape:  {X_test.shape}")
        logger.info(f"  y_test shape:  {y_test.shape}")
        logger.info(f"  Num features:  {num_features}")

        return TelemetryDataset(
            mission=mission,
            X_train=X_train,
            X_test=X_test,
            y_test=y_test.astype(int),
            num_features=num_features,
            metadata=mission_meta,
        )

    def load_combined_dataset(self) -> Tuple[TelemetryDataset, TelemetryDataset]:
        """
        Loads both MSL and SMAP datasets.

        Returns:
            Tuple of (msl_dataset, smap_dataset)
        """
        msl = self.load_spacecraft_data("MSL")
        smap = self.load_spacecraft_data("SMAP")
        return msl, smap


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    loader = NASATelemetryLoader()
    try:
        msl_ds = loader.load_spacecraft_data("MSL")
        print("MSL Summary:", msl_ds.summary())
        smap_ds = loader.load_spacecraft_data("SMAP")
        print("SMAP Summary:", smap_ds.summary())
    except Exception as e:
        print(f"Data loading test: {e}")
