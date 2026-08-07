"""
SystemCollector
================
Collects system-level metrics using psutil.

Gathers CPU, memory, disk, network, and process metrics in a single call.
Returns raw psutil values — no transformation here. The SystemAdapter
is responsible for mapping this output to the canonical TelemetryPayload.

Why keep collection and transformation separate?
  - This class can be unit-tested without importing any AEGIS schemas.
  - If psutil is replaced with another library, only this file changes.
  - The adapter can be changed (e.g. to filter fields) without re-collecting.
"""

import socket
from typing import Any

try:
    import psutil
    _PSUTIL_AVAILABLE = True
except ImportError:
    _PSUTIL_AVAILABLE = False

from collector.collectors.base_collector import BaseCollector


class SystemCollector(BaseCollector):
    """
    Collects system-level hardware and OS metrics via psutil.

    Usage:
        collector = SystemCollector()
        raw = collector.collect()
    """

    def collect(self) -> dict[str, Any]:
        """
        Collect a snapshot of all system metrics.

        Returns a flat/nested dict of raw psutil readings.
        Implement in Phase 2 by uncommenting the psutil calls below.
        """
        if not _PSUTIL_AVAILABLE:
            raise RuntimeError("psutil is not installed. Run: pip install psutil")

        # ── Phase 2: uncomment and implement ──────────────────────────────────
        # cpu_times = psutil.cpu_times_percent(interval=None)
        # mem = psutil.virtual_memory()
        # disk = psutil.disk_usage('/')
        # disk_io = psutil.disk_io_counters()
        # net = psutil.net_io_counters()
        # procs = psutil.pids()
        #
        # return {
        #     "hostname": socket.gethostname(),
        #     "cpu": {
        #         "percent": psutil.cpu_percent(interval=None),
        #         "per_core": psutil.cpu_percent(percpu=True),
        #         "frequency_mhz": psutil.cpu_freq().current if psutil.cpu_freq() else None,
        #         "load_avg": psutil.getloadavg(),
        #     },
        #     "memory": {
        #         "total": mem.total,
        #         "available": mem.available,
        #         "used": mem.used,
        #         "percent": mem.percent,
        #         "swap": psutil.swap_memory()._asdict(),
        #     },
        #     "disk": {
        #         "total": disk.total, "used": disk.used,
        #         "free": disk.free, "percent": disk.percent,
        #         "read_bytes": disk_io.read_bytes if disk_io else 0,
        #         "write_bytes": disk_io.write_bytes if disk_io else 0,
        #     },
        #     "network": net._asdict(),
        #     "processes": {"total": len(procs)},
        # }

        raise NotImplementedError("SystemCollector.collect() — implement in Phase 2")
