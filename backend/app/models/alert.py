"""
Alert Model
-----------
An alert is raised when an anomaly crosses a configured threshold.
Alerts are the user-visible artefact — anomalies are the internal ML event.

Design note: keeping Anomaly and Alert as separate tables lets us:
  - fire multiple alerts from one anomaly (e.g. email + webhook)
  - suppress alerts without losing the anomaly record
  - track acknowledgement state independently
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AlertStatus(str, PyEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    anomaly_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("anomalies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default=AlertStatus.OPEN, index=True
    )
    acknowledged_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    """True once the alert has been dispatched via webhook / email"""

    # ── Relationships ──────────────────────────────────────────────────────────
    anomaly: Mapped["Anomaly"] = relationship("Anomaly", lazy="select")  # type: ignore[name-defined]

    def __repr__(self) -> str:
        return f"<Alert {self.title!r} status={self.status}>"
