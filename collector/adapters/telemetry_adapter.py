"""
TelemetryAdapter
=================
Maps the raw dict from SystemCollector into the canonical TelemetryPayload
schema defined in backend/app/schemas/telemetry.py.

Note: The collector intentionally does NOT import from the backend package.
Instead, TelemetryPayload is defined independently here (or imported from
a shared `schemas` package if the project grows to warrant one).
For now, we import directly from the backend schemas — the collector and
backend live in the same repository and the same Python environment.
"""

import socket
from datetime import datetime, timezone
from typing import Any

from collector.adapters.base_adapter import BaseAdapter


class TelemetryAdapter(BaseAdapter):
    """
    Converts raw SystemCollector output into a TelemetryPayload dict.

    Returns a plain dict (not a Pydantic model) so the collector has no
    hard dependency on the backend's Pydantic version.
    The backend validates the payload on ingest.
    """

    def adapt(self, raw: dict[str, Any]) -> dict[str, Any]:
        """
        Transform the raw psutil dict into the TelemetryPayload structure.
        Implement in Phase 2 alongside SystemCollector.collect().
        """
        # Phase 2: map raw dict keys to TelemetryPayload fields.
        # Example (adjust keys to match what SystemCollector returns):
        #
        # cpu = raw["cpu"]
        # mem = raw["memory"]
        # disk = raw["disk"]
        # net = raw["network"]
        # procs = raw.get("processes", {})
        #
        # return {
        #     "hostname": raw.get("hostname", socket.gethostname()),
        #     "collected_at": datetime.now(tz=timezone.utc).isoformat(),
        #     "agent_version": "0.1.0",
        #     "cpu": {
        #         "percent": cpu["percent"],
        #         "per_core": cpu.get("per_core", []),
        #         "frequency_mhz": cpu.get("frequency_mhz"),
        #         "load_avg_1m": cpu["load_avg"][0] if "load_avg" in cpu else None,
        #         "load_avg_5m": cpu["load_avg"][1] if "load_avg" in cpu else None,
        #         "load_avg_15m": cpu["load_avg"][2] if "load_avg" in cpu else None,
        #     },
        #     "memory": {
        #         "total_bytes": mem["total"],
        #         "available_bytes": mem["available"],
        #         "used_bytes": mem["used"],
        #         "percent": mem["percent"],
        #         "swap_total_bytes": mem["swap"].get("total", 0),
        #         "swap_used_bytes": mem["swap"].get("used", 0),
        #         "swap_percent": mem["swap"].get("percent", 0.0),
        #     },
        #     "disk": {
        #         "total_bytes": disk["total"],
        #         "used_bytes": disk["used"],
        #         "free_bytes": disk["free"],
        #         "percent": disk["percent"],
        #         "mount_point": "/",
        #         "read_bytes": disk.get("read_bytes", 0),
        #         "write_bytes": disk.get("write_bytes", 0),
        #     },
        #     "network": {
        #         "bytes_sent": net.get("bytes_sent", 0),
        #         "bytes_recv": net.get("bytes_recv", 0),
        #         "packets_sent": net.get("packets_sent", 0),
        #         "packets_recv": net.get("packets_recv", 0),
        #         "errors_in": net.get("errin", 0),
        #         "errors_out": net.get("errout", 0),
        #     },
        #     "processes": {"total": procs.get("total", 0)},
        #     "extra": {},
        # }

        raise NotImplementedError("TelemetryAdapter.adapt() — implement in Phase 2")
