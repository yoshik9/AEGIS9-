"""
Formatting Utilities
---------------------
Human-readable formatting helpers for metrics and sizes.
No imports from other app modules — purely stdlib.
"""


def bytes_to_human(num_bytes: int) -> str:
    """
    Convert a byte count to a human-readable string.
    e.g. 1536 → '1.5 KB', 2097152 → '2.0 MB'
    """
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(num_bytes) < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024  # type: ignore[assignment]
    return f"{num_bytes:.1f} PB"


def percent_to_str(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string. e.g. 83.5 → '83.5%'"""
    return f"{value:.{decimals}f}%"


def duration_to_human(seconds: float) -> str:
    """
    Convert seconds to a human-readable uptime string.
    e.g. 3725 → '1h 2m 5s'
    """
    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)
