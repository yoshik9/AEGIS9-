"""
Collector Scheduler
===================
Triggers metric collection on a regular background interval and forwards
the normalized telemetry payload to the FastAPI backend ingestion endpoint.
"""

import asyncio
import logging
import httpx
from typing import Optional
from collector.collectors.system_collector import SystemCollector
from collector.adapters.telemetry_adapter import TelemetryAdapter

logger = logging.getLogger(__name__)

class CollectionScheduler:
    """
    Schedules and runs metric collection jobs.
    """
    def __init__(self, interval_seconds: float = 5.0, api_url: str = "http://localhost:8000/api/v1/telemetry/ingest"):
        self.interval_seconds = interval_seconds
        self.api_url = api_url
        self.collector = SystemCollector()
        self.adapter = TelemetryAdapter()
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start the background scheduler loop."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(f"Scheduler started with interval {self.interval_seconds}s")

    async def stop(self) -> None:
        """Stop the background scheduler loop."""
        if not self._running:
            return
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Scheduler stopped")

    async def _run_loop(self) -> None:
        while self._running:
            try:
                # 1. Collect
                raw_data = self.collector.collect()
                # 2. Adapt/Normalize
                payload = self.adapter.adapt(raw_data)
                # 3. Ship/Ingest
                await self._send_payload(payload)
            except NotImplementedError as e:
                logger.warning(f"Feature not fully implemented: {e}. Sleeping...")
            except Exception as e:
                logger.error(f"Error during collection cycle: {e}")
            await asyncio.sleep(self.interval_seconds)

    async def _send_payload(self, payload: dict) -> None:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(self.api_url, json={"payload": payload}, timeout=5.0)
                if response.status_code == 200:
                    logger.debug("Telemetry payload sent successfully.")
                else:
                    logger.warning(f"Backend returned non-200 status code: {response.status_code}")
            except Exception as e:
                logger.error(f"Failed to transmit telemetry to backend: {e}")
