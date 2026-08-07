"""
NASA Telemetry Adapter
======================
Extends BaseAdapter to validate and normalize raw NASA telemetry payloads into
the AEGIS unified schema. Rejects corrupted or invalid records with structured logging.
"""

import logging
from typing import Any, Dict
import numpy as np

from collector.adapters.base_adapter import BaseAdapter

logger = logging.getLogger("AEGIS_TelemetryAdapter")


class TelemetryValidationError(ValueError):
    """Raised when incoming telemetry fails validation rules."""
    pass


class NASATelemetryAdapter(BaseAdapter):
    """
    Adapter that validates raw NASA telemetry payloads and normalizes them
    into the canonical AEGIS pipeline schema.
    """

    def __init__(self, expected_features: int = 25) -> None:
        """
        Args:
            expected_features: Expected number of feature dimensions in telemetry payload.
        """
        self.expected_features = expected_features

    def adapt(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transforms and normalizes a raw collector record into AEGIS common schema.

        Args:
            raw: Raw dictionary produced by NASATelemetryCollector.collect().

        Returns:
            Normalized dictionary adhering to AEGIS common schema.

        Raises:
            TelemetryValidationError: If validation fails.
        """
        # Validate payload format
        if not isinstance(raw, dict):
            logger.error("Rejected record: Telemetry raw payload is not a dictionary.", extra={"stage": "ADAPTER"})
            raise TelemetryValidationError("Payload must be a dictionary.")

        required_keys = ["telemetry_id", "mission", "raw_features", "collected_at"]
        for key in required_keys:
            if key not in raw:
                msg = f"Rejected record: Missing required key '{key}' in telemetry payload."
                logger.error(msg, extra={"stage": "ADAPTER", "telemetry_id": raw.get("telemetry_id", "-")})
                raise TelemetryValidationError(msg)

        raw_features = raw["raw_features"]
        if not isinstance(raw_features, (np.ndarray, list)):
            msg = f"Rejected record {raw['telemetry_id']}: raw_features must be ndarray or list."
            logger.error(msg, extra={"stage": "ADAPTER", "telemetry_id": raw["telemetry_id"]})
            raise TelemetryValidationError(msg)

        feat_arr = np.asarray(raw_features, dtype=np.float32)

        # Validate dimensions & check NaN/Inf
        if feat_arr.size == 0:
            msg = f"Rejected record {raw['telemetry_id']}: empty feature array."
            logger.error(msg, extra={"stage": "ADAPTER", "telemetry_id": raw["telemetry_id"]})
            raise TelemetryValidationError(msg)

        if np.isnan(feat_arr).any() or np.isinf(feat_arr).any():
            msg = f"Rejected record {raw['telemetry_id']}: contains NaN or Infinite values."
            logger.error(msg, extra={"stage": "ADAPTER", "telemetry_id": raw["telemetry_id"]})
            raise TelemetryValidationError(msg)

        # Build normalized common schema dictionary
        normalized = {
            "telemetry_id": str(raw["telemetry_id"]),
            "mission": str(raw["mission"]),
            "record_index": int(raw.get("record_index", 0)),
            "collected_at": str(raw["collected_at"]),
            "features": feat_arr,
            "num_features": len(feat_arr),
            "true_label": int(raw.get("true_label", 0)),
            "source": str(raw.get("source", "NASA_Collector")),
            "hostname": f"spacecraft-{raw['mission'].lower()}-node-1",
        }

        return normalized
