"""
MetricSnapshot Model
---------------------
Stores a single point-in-time snapshot of system telemetry collected by psutil.

One row = one collection cycle (default: every 5 seconds).
The `metrics` JSONB column holds the raw reading so we can evolve the schema
without migrations — structured columns hold the most-queried fields.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"

    # ── Primary key ────────────────────────────────────────────────────────────
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # ── Timestamp ──────────────────────────────────────────────────────────────
    # server_default keeps insert fast; Python-side `default` is a fallback.
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # ── Structured columns (indexed for time-series queries) ───────────────────
    hostname: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    cpu_percent: Mapped[float] = mapped_column(Float, nullable=False)
    memory_percent: Mapped[float] = mapped_column(Float, nullable=False)
    disk_percent: Mapped[float] = mapped_column(Float, nullable=False)
    net_bytes_sent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    net_bytes_recv: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # ── Raw payload (schema-flexible) ──────────────────────────────────────────
    # Stores full psutil output so no data is lost during schema evolution.
    raw_metrics: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    # ── Table-level indexes ────────────────────────────────────────────────────
    __table_args__ = (
        # Most queries will filter by hostname + time range
        Index("ix_metric_snapshots_hostname_collected_at", "hostname", "collected_at"),
    )

    def __repr__(self) -> str:
        return f"<MetricSnapshot host={self.hostname} at={self.collected_at}>"
