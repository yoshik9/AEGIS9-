"""
Anomaly Model
--------------
Records an anomaly detected by the ML engine for a specific metric snapshot.
Each anomaly links back to the snapshot that triggered it and stores:
  - which metric was anomalous
  - the ML model's confidence score
  - a human-readable explanation (populated by the XAI layer later)
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AnomalySeverity(str, PyEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Anomaly(Base):
    __tablename__ = "anomalies"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("metric_snapshots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    metric_name: Mapped[str] = mapped_column(String(100), nullable=False)
    """e.g. 'cpu_percent', 'memory_percent'"""

    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    """0.0–1.0 — higher means more anomalous"""

    severity: Mapped[str] = mapped_column(
        String(20), nullable=False, default=AnomalySeverity.LOW
    )

    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    """Natural language explanation from the XAI layer (populated later)"""

    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    """Semantic version of the ML model that flagged this anomaly"""

    # ── Relationships ──────────────────────────────────────────────────────────
    snapshot: Mapped["MetricSnapshot"] = relationship("MetricSnapshot", lazy="select")  # type: ignore[name-defined]

    def __repr__(self) -> str:
        return f"<Anomaly metric={self.metric_name} score={self.anomaly_score:.2f}>"
