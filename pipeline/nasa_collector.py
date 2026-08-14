"""
NASA Telemetry Collector
========================
Extends BaseCollector to ingest real NASA spacecraft time-series data (MSL / SMAP).
Simulates real-time telemetry streaming row-by-row with configurable intervals.
"""

import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, Optional
import numpy as np

from collector.collectors.base_collector import BaseCollector
from ml.preprocessing.data_loader import NASATelemetryLoader, TelemetryDataset


class NASATelemetryCollector(BaseCollector):
    """
    Telemetry collector strategy for NASA MSL and SMAP datasets.
    Implements stream simulation with configurable sampling intervals.
    """

    def __init__(
        self,
        mission: str = "SMAP",
        data_dir: Optional[Path | str] = None,
        interval_ms: float = 0.0,
    ) -> None:
        """
        Initialize NASA Telemetry Collector.

        Args:
            mission: "SMAP" or "MSL"
            data_dir: Path to raw NASA dataset directory (optional)
            interval_ms: Delay in milliseconds between consecutive record streamings
        """
        self.mission = mission.upper()
        self.interval_ms = interval_ms
        self.loader = NASATelemetryLoader(data_dir=data_dir)
        self.dataset: Optional[TelemetryDataset] = None
        self._current_index: int = 0
        self._load_data()

    def _load_data(self) -> None:
        """Loads dataset arrays using existing NASATelemetryLoader."""
        self.dataset = self.loader.load_spacecraft_data(self.mission)
        self._current_index = 0

    def collect(self) -> Dict[str, Any]:
        """
        Collects a single telemetry snapshot (row) from the loaded dataset.
        Moves internal pointer to the next record. Wraps around if dataset ends.

        Returns:
            Dict containing raw telemetry values, telemetry_id, timestamp, metadata.
        """
        if self.dataset is None or len(self.dataset.X_test) == 0:
            raise RuntimeError(f"NASA Telemetry dataset for {self.mission} is empty or not loaded.")

        if self._current_index >= len(self.dataset.X_test):
            # Loop around to beginning for continuous streaming
            self._current_index = 0

        idx = self._current_index
        raw_features = self.dataset.X_test[idx]
        true_label = int(self.dataset.y_test[idx]) if idx < len(self.dataset.y_test) else 0

        telemetry_id = f"TEL-{self.mission}-{idx:06d}-{uuid.uuid4().hex[:6]}"
        collected_at = datetime.now(timezone.utc).isoformat()

        record = {
            "telemetry_id": telemetry_id,
            "mission": self.mission,
            "record_index": idx,
            "collected_at": collected_at,
            "raw_features": raw_features,
            "num_features": len(raw_features),
            "true_label": true_label,
            "source": f"NASA_{self.mission}_TestSet",
        }

        self._current_index += 1

        if self.interval_ms > 0:
            time.sleep(self.interval_ms / 1000.0)

        return record

    def stream(self, max_records: Optional[int] = None) -> Generator[Dict[str, Any], None, None]:
        """
        Generator yielding telemetry records sequentially.

        Args:
            max_records: Maximum number of records to stream. If None, streams full dataset once.
        """
        total_records = len(self.dataset.X_test) if self.dataset else 0
        limit = max_records if max_records is not None else total_records

        for _ in range(limit):
            yield self.collect()

    def reset(self) -> None:
        """Reset stream index to start of dataset."""
        self._current_index = 0

    @property
    def total_records(self) -> int:
        return len(self.dataset.X_test) if self.dataset else 0
