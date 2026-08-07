"""
Time Utilities
---------------
UTC-aware timestamp helpers used throughout the backend.
No imports from other app modules — purely stdlib.
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Return the current UTC time as a timezone-aware datetime."""
    return datetime.now(tz=timezone.utc)


def to_iso8601(dt: datetime) -> str:
    """Format a datetime as an ISO-8601 UTC string (e.g. '2024-01-15T10:30:00Z')."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def minutes_ago(minutes: int) -> datetime:
    """Return a UTC datetime N minutes in the past. Useful for query time windows."""
    from datetime import timedelta
    return utcnow() - timedelta(minutes=minutes)
