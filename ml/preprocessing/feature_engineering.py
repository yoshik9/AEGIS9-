"""
AEGIS ML Module — Telemetry Feature Engineering
=================================================
Computes advanced temporal features for spacecraft telemetry time series:
- Rolling statistical aggregations (mean, std, min, max, EMA)
- 1st & 2nd order time derivatives (rates of change & acceleration)
- 3D sequence window tensors (samples, window_size, features) for sequence ML models (LSTM/Autoencoders/Transformers).
Saves output arrays to datasets/processed.
"""

import logging
from pathlib import Path
from typing import Tuple, Dict, Any, Optional
import numpy as np
import pandas as pd

from ml.preprocessing.data_loader import NASATelemetryLoader, TelemetryDataset
from ml.preprocessing.preprocessing import TelemetryPreprocessor

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("TelemetryFeatureEngineer")


class TelemetryFeatureEngineer:
    """
    Feature engineering suite for multivariate spacecraft telemetry time-series.
    """

    def __init__(self, processed_dir: Optional[str | Path] = None):
        """
        Initialize feature engineer with target storage directory.
        """
        if processed_dir is None:
            base_dir = Path(__file__).resolve().parents[2]
            self.processed_dir = base_dir / "datasets" / "processed"
        else:
            self.processed_dir = Path(processed_dir)

        self.processed_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"TelemetryFeatureEngineer initialized. Target dir: {self.processed_dir}")

    def add_rolling_features(self, X: np.ndarray, window_size: int = 5) -> np.ndarray:
        """
        Calculates rolling window statistics (mean, std) for each feature cleanly.

        Args:
            X: 2D feature matrix (timesteps, features).
            window_size: Rolling window width in timesteps.

        Returns:
            Concatenated feature matrix with added rolling feature columns.
        """
        logger.info(f"Adding rolling statistical features (window_size={window_size})...")
        df = pd.DataFrame(X)

        rolling_mean = df.rolling(window=window_size, min_periods=1).mean().values
        rolling_std = df.rolling(window=window_size, min_periods=1).std().fillna(0).values

        X_engineered = np.hstack([X, rolling_mean, rolling_std])
        logger.info(f"Expanded feature dimensions from {X.shape[1]} -> {X_engineered.shape[1]}")
        return X_engineered

    def add_temporal_derivatives(self, X: np.ndarray) -> np.ndarray:
        """
        Calculates 1st order (velocity/difference) and 2nd order (acceleration) temporal differences.

        Args:
            X: Feature array (timesteps, features).

        Returns:
            Extended matrix containing original features + 1st derivatives + 2nd derivatives.
        """
        logger.info("Computing 1st & 2nd order temporal derivatives (rate of change)...")
        # 1st order difference: dx_t = x_t - x_{t-1}
        dx = np.diff(X, axis=0, prepend=X[:1, :])
        
        # 2nd order difference: d2x_t = dx_t - dx_{t-1}
        d2x = np.diff(dx, axis=0, prepend=dx[:1, :])

        X_engineered = np.hstack([X, dx, d2x])
        logger.info(f"Extended features with derivatives: {X.shape[1]} -> {X_engineered.shape[1]}")
        return X_engineered

    def create_sliding_sequences(
        self, X: np.ndarray, y: Optional[np.ndarray] = None, window_size: int = 50, step: int = 1
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Converts 2D time series matrix into 3D sliding window sequence tensors using memory-strided views.

        Args:
            X: 2D feature matrix (timesteps, features).
            y: Optional 1D anomaly target labels array (timesteps,).
            window_size: Length of each historical sequence window.
            step: Stride size between consecutive windows.

        Returns:
            X_seq of shape (num_windows, window_size, features)
            y_seq of shape (num_windows,) where sequence is labeled 1 if any anomaly occurs in window.
        """
        logger.info(f"Constructing sliding 3D sequences (window_size={window_size}, step={step})...")
        num_timesteps, num_features = X.shape
        if num_timesteps < window_size:
            raise ValueError(f"Insufficient timesteps ({num_timesteps}) for window_size {window_size}")

        num_windows = (num_timesteps - window_size) // step + 1
        
        # Fast strided 3D array creation
        shape = (num_windows, window_size, num_features)
        strides = (X.strides[0] * step, X.strides[0], X.strides[1])
        X_seq_arr = np.lib.stride_tricks.as_strided(X, shape=shape, strides=strides)

        y_seq_arr = None
        if y is not None:
            # Vectorized window anomaly check using strided view on target labels
            y_shape = (num_windows, window_size)
            y_strides = (y.strides[0] * step, y.strides[0])
            y_windows = np.lib.stride_tricks.as_strided(y, shape=y_shape, strides=y_strides)
            y_seq_arr = np.any(y_windows == 1, axis=1).astype(int)

        logger.info(f"Generated sequence tensor shape: {X_seq_arr.shape}")
        if y_seq_arr is not None:
            anom_seq_pct = round(float(np.mean(y_seq_arr)) * 100, 2)
            logger.info(f"Generated target labels shape: {y_seq_arr.shape} ({anom_seq_pct}% anomalous sequences)")

        return X_seq_arr, y_seq_arr

    def process_and_save_engineered_dataset(
        self,
        dataset: TelemetryDataset,
        window_size: int = 50,
        rolling_win: int = 5,
        step: int = 5
    ) -> Dict[str, Any]:
        """
        Executes end-to-end feature engineering pipeline (scaling -> derivatives -> rolling -> 3D sequences)
        and persists output arrays to datasets/processed/.
        """
        logger.info(f"--- Running Feature Engineering for {dataset.mission} ---")
        
        # 1. Scale datasets cleanly
        preprocessor = TelemetryPreprocessor(method="standard")
        X_tr_scaled, X_te_scaled = preprocessor.fit_transform(dataset)

        # 2. Extract temporal derivatives
        X_tr_der = self.add_temporal_derivatives(X_tr_scaled)
        X_te_der = self.add_temporal_derivatives(X_te_scaled)

        # 3. Add rolling window features
        X_tr_fe = self.add_rolling_features(X_tr_der, window_size=rolling_win)
        X_te_fe = self.add_rolling_features(X_te_der, window_size=rolling_win)

        # 4. Construct 3D sequence tensors for deep learning models
        X_tr_seq, _ = self.create_sliding_sequences(X_tr_fe, window_size=window_size, step=step)
        X_te_seq, y_te_seq = self.create_sliding_sequences(X_te_fe, y=dataset.y_test, window_size=window_size, step=step)

        # 5. Save output .npz dataset
        out_filename = self.processed_dir / f"{dataset.mission.lower()}_engineered.npz"
        np.savez_compressed(
            out_filename,
            X_train_2d=X_tr_fe.astype(np.float32),
            X_test_2d=X_te_fe.astype(np.float32),
            X_train_3d=X_tr_seq.astype(np.float32),
            X_test_3d=X_te_seq.astype(np.float32),
            y_test_2d=dataset.y_test,
            y_test_3d=y_te_seq,
            mission=dataset.mission,
            window_size=window_size,
        )

        logger.info(f"Saved engineered {dataset.mission} dataset to {out_filename} ({out_filename.stat().st_size} bytes)")
        
        return {
            "mission": dataset.mission,
            "X_train_2d_shape": X_tr_fe.shape,
            "X_test_2d_shape": X_te_fe.shape,
            "X_train_3d_shape": X_tr_seq.shape,
            "X_test_3d_shape": X_te_seq.shape,
            "saved_file": str(out_filename),
        }


if __name__ == "__main__":
    loader = NASATelemetryLoader()
    engineer = TelemetryFeatureEngineer()

    for mission_name in ["MSL", "SMAP"]:
        try:
            ds = loader.load_spacecraft_data(mission_name)
            summary = engineer.process_and_save_engineered_dataset(ds, window_size=50, rolling_win=5, step=5)
            print(f"\n{mission_name} Feature Engineering Summary:")
            for k, v in summary.items():
                print(f"  {k}: {v}")
        except Exception as err:
            logger.error(f"Feature engineering failed for {mission_name}: {err}", exc_info=True)
