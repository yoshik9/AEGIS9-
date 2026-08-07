"""
BaseCollector — Abstract Interface
====================================
All metric collectors must inherit from BaseCollector and implement `collect()`.

The Strategy pattern here means the scheduler doesn't care *how* metrics are
collected — it just calls `collect()` and gets back a raw dict.

This makes it easy to:
  - Swap psutil for a different library without touching the scheduler
  - Add a NetworkCollector, DockerCollector, GPUCollector, etc.
  - Mock the collector in unit tests (subclass with fixed return values)
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseCollector(ABC):
    """
    Abstract base class for all metric collectors.

    Each subclass represents one data source (system, network, docker, etc.).
    The `collect()` method gathers raw data and returns it as a dict.
    The adapter layer is responsible for normalising that dict into a schema.
    """

    @abstractmethod
    def collect(self) -> dict[str, Any]:
        """
        Collect metrics from the data source.

        Returns:
            A raw dict of metric values. The shape is specific to each
            collector and is normalised by the corresponding adapter.
        """
        ...

    @property
    def name(self) -> str:
        """Human-readable name of this collector (defaults to class name)."""
        return self.__class__.__name__
