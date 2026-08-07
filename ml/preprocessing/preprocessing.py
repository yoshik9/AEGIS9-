"""
AEGIS ML Module — Telemetry Data Preprocessing
================================================
Implements leak-free preprocessing for multivariate spacecraft telemetry.
Handles missing values, outlier clipping, and data scaling (StandardScaler, RobustScaler, MinMaxScaler).
Saves processed datasets to datasets/processed.
"""

import logging
from pathlib import Path
from typing import Tuple, Dict, Any, Optional, Literal
import numpy as np
from sklearn.preprocessing import StandardScaler, RobustScaler, MinMaxScaler

from ml.preprocessing.data_loader import NASATelemetryLoader, TelemetryDataset

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("TelemetryPreprocessor")

ScalerType = Literal["standard", "robust", "minmax"]


class TelemetryPreprocessor:
    """
    Modular preprocessor for spacecraft telemetry data avoiding data leakage by fitting scalers strictly on training data.
    """

    def __init__(self, method: ScalerType = "standard", processed_dir: Optional[str | Path] = None):
        """
        Initialize preprocessor with scaling method and target save directory.

        Args:
            method: 'standard', 'robust', or 'minmax'.
            processed_dir: Destination folder for output processed datasets.
        """
        self.method = method.lower()
        if processed_dir is None:
            base_dir = Path(__file__).resolve().parents[2]
            self.processed_dir = base_dir / "datasets" / "processed"
        else:
            self.processed_dir = Path(processed_dir)

        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.scaler = self._init_scaler(self.method)
        logger.info(f"TelemetryPreprocessor initialized with method='{self.method}'. Target dir: {self.processed_dir}")

    def _init_scaler(self, method: str):
        """Initializes scaler instance based on chosen method."""
        if method == "standard":
            return StandardScaler()
        elif method == "robust":
            return RobustScaler()
        elif method == "minmax":
            return MinMaxScaler(feature_range=(-1, 1))
        else:
            raise ValueError(f"Unsupported scaling method '{method}'. Choose 'standard', 'robust', or 'minmax'.")

    def handle_missing_values(self, X: np.ndarray) -> np.ndarray:
        """
        Imputes missing values (NaNs) using linear interpolation along time axis, 
        followed by forward/backward fill for boundary NaNs.
        """
        if not np.isnan(X).any():
            return X.copy()

        logger.info("Handling missing values (NaNs) via linear interpolation...")
        X_clean = X.copy()
        
        for col_idx in range(X_clean.shape[1]):
            col = X_clean[:, col_idx]
            if np.isnan(col).any():
                nans = np.isnan(col)
                x_indices = np.arange(len(col))
                col[nans] = np.interp(x_indices[nans], x_indices[~nans], col[~nans])
                X_clean[:, col_idx] = col

        return X_clean

    def clip_outliers(self, X: np.ndarray, quantile_lower: float = 0.001, quantile_upper: float = 0.999) -> np.ndarray:
        """
        Clips extreme anomaly outliers outside percentile thresholds to prevent numerical instability.
        """
        X_clipped = X.copy()
        lower_bounds = np.percentile(X_clipped, quantile_lower * 100, axis=0)
        upper_bounds = np.percentile(X_clipped, quantile_upper * 100, axis=0)

        for col in range(X_clipped.shape[1]):
            X_clipped[:, col] = np.clip(X_clipped[:, col], lower_bounds[col], upper_bounds[col])

        return X_clipped

    def fit_transform(self, dataset: TelemetryDataset, clip: bool = True) -> Tuple[np.ndarray, np.ndarray]:
        """
        Fits scaler strictly on X_train, and transforms both X_train and X_test to prevent leakage.

        Args:
            dataset: TelemetryDataset containing raw X_train and X_test.
            clip: Whether to apply quantile clipping before scaling.

        Returns:
            Tuple of (X_train_scaled, X_test_scaled).
        """
        logger.info(f"Preprocessing telemetry dataset for mission: {dataset.mission}")
        
        # 1. Missing values
        X_tr = self.handle_missing_values(dataset.X_train)
        X_te = self.handle_missing_values(dataset.X_test)

        # 2. Outlier Clipping
        if clip:
            logger.info("Clipping extreme telemetry values outside [0.1%, 99.9%] quantiles...")
            X_tr = self.clip_outliers(X_tr)

        # 3. Fit scaler on train only, transform both train & test
        logger.info(f"Fitting {self.scaler.__class__.__name__} on X_train and transforming X_train & X_test...")
        X_tr_scaled = self.scaler.fit_transform(X_tr)
        X_te_scaled = self.scaler.transform(X_te)

        logger.info(f"Scaled X_train shape: {X_tr_scaled.shape}, X_test shape: {X_te_scaled.shape}")
        return X_tr_scaled, X_te_scaled

    def save_processed_dataset(self, dataset: TelemetryDataset, X_tr_scaled: np.ndarray, X_te_scaled: np.ndarray) -> Path:
        """
        Saves scaled features and test labels into compressed .npz archive in datasets/processed.
        """
        out_filename = self.processed_dir / f"{dataset.mission.lower()}_processed.npz"
        
        np.savez_compressed(
            out_filename,
            X_train=X_tr_scaled,
            X_test=X_te_scaled,
            y_test=dataset.y_test,
            scaling_method=self.method,
            mission=dataset.mission,
        )
        
        logger.info(f"Saved processed {dataset.mission} dataset to {out_filename} ({out_filename.stat().st_size} bytes)")
        return out_filename

    def process_and_save(self, dataset: TelemetryDataset, clip: bool = True) -> Dict[str, Any]:
        """
        Executes full preprocessing pipeline and persists output dataset.
        """
        X_tr_scaled, X_te_scaled = self.fit_transform(dataset, clip=clip)
        out_path = self.save_processed_dataset(dataset, X_tr_scaled, X_te_scaled)
        
        return {
            "mission": dataset.mission,
            "scaling_method": self.method,
            "X_train_shape": X_tr_scaled.shape,
            "X_test_shape": X_te_scaled.shape,
            "y_test_shape": dataset.y_test.shape,
            "saved_file": str(out_path),
        }


if __name__ == "__main__":
    loader = NASATelemetryLoader()
    preprocessor = TelemetryPreprocessor(method="standard")

    for mission_name in ["MSL", "SMAP"]:
        try:
            ds = loader.load_spacecraft_data(mission_name)
            res = preprocessor.process_and_save(ds)
            print(f"\n{mission_name} Preprocessing Summary:", res)
        except Exception as err:
            logger.error(f"Preprocessing error for {mission_name}: {err}", exc_info=True)
