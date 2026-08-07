"""
BaseAdapter — Abstract Interface
==================================
Adapters transform the raw dict from a Collector into a structured schema
object that the backend API expects.

The Adapter pattern decouples the collection format from the API contract.
If the backend schema changes, only the adapter needs updating — not every
collector. If a new collector is added, only its adapter needs to be written.
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseAdapter(ABC):
    """
    Transforms raw collector output into a structured payload.

    Type parameter T should be the target Pydantic schema (e.g. TelemetryPayload).
    """

    @abstractmethod
    def adapt(self, raw: dict[str, Any]) -> Any:
        """
        Convert a raw collector dict into a validated schema object.

        Args:
            raw: The dict returned by a BaseCollector.collect() call.

        Returns:
            A validated Pydantic model instance ready to be sent to the API.
        """
        ...
