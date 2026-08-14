"""
NASATelemetryCollector — reset() Unit Tests
============================================
Verifies that reset() correctly resets the stream index to zero.
This test covers the bug fix for the missing `self` parameter on reset().
"""

import sys
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from pipeline.nasa_collector import NASATelemetryCollector


# ── Fixtures ───────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def msl_collector() -> NASATelemetryCollector:
    """MSL collector instance shared across this module's tests."""
    return NASATelemetryCollector(mission="MSL")


# ── reset() bug-fix tests ──────────────────────────────────────────────────────

def test_reset_does_not_raise(msl_collector: NASATelemetryCollector):
    """Calling reset() on an instance must not raise TypeError (was missing self)."""
    try:
        msl_collector.reset()
    except TypeError as exc:
        pytest.fail(f"reset() raised TypeError — self parameter may still be missing: {exc}")


def test_reset_sets_index_to_zero(msl_collector: NASATelemetryCollector):
    """After advancing the stream, reset() must return _current_index to 0."""
    # Advance a few records
    for _ in range(5):
        msl_collector.collect()

    assert msl_collector._current_index == 5, "Expected index to be 5 after 5 collects"

    msl_collector.reset()

    assert msl_collector._current_index == 0, "Expected index to be 0 after reset()"


def test_reset_allows_re_streaming_from_start(msl_collector: NASATelemetryCollector):
    """After reset, the first collected record should have record_index == 0."""
    msl_collector.reset()
    record = msl_collector.collect()
    assert record["record_index"] == 0, (
        f"First record after reset should be index 0, got {record['record_index']}"
    )


def test_multiple_resets_are_idempotent(msl_collector: NASATelemetryCollector):
    """Calling reset() multiple times must always leave _current_index at 0."""
    msl_collector.collect()
    msl_collector.collect()
    msl_collector.reset()
    msl_collector.reset()
    assert msl_collector._current_index == 0


def test_reset_consistent_with_total_records(msl_collector: NASATelemetryCollector):
    """total_records must remain unchanged after reset."""
    total_before = msl_collector.total_records
    for _ in range(10):
        msl_collector.collect()
    msl_collector.reset()
    assert msl_collector.total_records == total_before
