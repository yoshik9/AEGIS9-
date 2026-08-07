"""
Application Constants
----------------------
Single source of truth for magic numbers, string literals, and enum-like
values that are used across multiple modules.

Rule: if a value appears in more than one file, it belongs here.
"""

from enum import Enum


# ── Telemetry ──────────────────────────────────────────────────────────────────

class MetricName(str, Enum):
    """Names of the system metrics tracked by AEGIS."""
    CPU_PERCENT = "cpu_percent"
    MEMORY_PERCENT = "memory_percent"
    DISK_PERCENT = "disk_percent"
    NET_BYTES_SENT = "net_bytes_sent"
    NET_BYTES_RECV = "net_bytes_recv"


# ── Anomaly thresholds (defaults; can be overridden via config) ─────────────────

ANOMALY_SCORE_LOW = 0.3
ANOMALY_SCORE_MEDIUM = 0.55
ANOMALY_SCORE_HIGH = 0.75
ANOMALY_SCORE_CRITICAL = 0.90

# ── Pagination ─────────────────────────────────────────────────────────────────

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 500

# ── API ────────────────────────────────────────────────────────────────────────

API_V1_PREFIX = "/api/v1"

# ── Health score thresholds (0–100) ───────────────────────────────────────────

HEALTH_SCORE_GOOD = 80
HEALTH_SCORE_DEGRADED = 50
HEALTH_SCORE_CRITICAL = 30
