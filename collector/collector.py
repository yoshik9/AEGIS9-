"""
Collector — Entry Point
========================
The AEGIS Telemetry Collector is a standalone process (separate from the
FastAPI backend) responsible for:

  1. Collecting raw system metrics via psutil (or other collectors)
  2. Normalising them into the canonical TelemetryPayload schema
  3. Forwarding them to the backend's ingest API

Why a separate process?
-----------------------
Keeping collection decoupled from the web backend means:
  - The collector can run on a remote machine, collecting its own metrics
  - A backend crash does not stop data collection (and vice versa)
  - The two components can be scaled, deployed, and restarted independently
  - The collector has no database dependency — it simply POSTs to an HTTP API

Running the collector:
  python -m collector.collector

Environment variables (all optional, fall back to defaults):
  COLLECTOR_INTERVAL   — polling interval in seconds (default: 5)
  COLLECTOR_API_URL    — backend ingest URL (default: http://localhost:8000/api/v1)
  COLLECTOR_HOSTNAME   — override hostname (default: socket.gethostname())
"""

import logging
import signal
import sys

logger = logging.getLogger(__name__)


def main() -> None:
    """
    Collector process entry point.

    Starts the scheduler which fires the collection → normalise → send
    pipeline on a fixed interval.

    Implement in Phase 2:
        from collector.scheduler.scheduler import CollectionScheduler
        scheduler = CollectionScheduler()
        scheduler.start()
    """
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    logger.info("AEGIS Collector starting — implement collection in Phase 2")

    # Graceful shutdown on SIGINT / SIGTERM
    def _shutdown(sig, frame):
        logger.info("Collector shutting down")
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)


if __name__ == "__main__":
    main()
