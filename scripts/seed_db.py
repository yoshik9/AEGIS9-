"""
Database Seeder Script
======================
Populates the database with initial simulated metric snapshots, anomaly records, and mock alerts
for demonstration and UI development purposes.
"""

import asyncio
import uuid
import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.db.session import AsyncSessionLocal
from backend.app.models.metric_snapshot import MetricSnapshot
from backend.app.models.anomaly import Anomaly
from backend.app.models.alert import Alert

async def seed():
    print("Starting database seeding...")
    async with AsyncSessionLocal() as session:
        try:
            # 1. Create a Metric Snapshot
            snapshot_id = uuid.uuid4()
            snapshot = MetricSnapshot(
                id=snapshot_id,
                collected_at=datetime.datetime.now(datetime.timezone.utc),
                hostname="workstation-demo",
                cpu_percent=89.5,
                memory_percent=78.2,
                disk_percent=45.0,
                net_bytes_sent=45000,
                net_bytes_recv=98000,
                raw_metrics={"info": "Seeded mock data point"}
            )
            session.add(snapshot)

            # 2. Create an Anomaly
            anomaly_id = uuid.uuid4()
            anomaly = Anomaly(
                id=anomaly_id,
                snapshot_id=snapshot_id,
                detected_at=datetime.datetime.now(datetime.timezone.utc),
                metric_name="cpu_percent",
                anomaly_score=0.92,
                severity="critical",
                explanation="CPU spike detected during simulated compute workload run.",
                model_version="0.1.0"
            )
            session.add(anomaly)

            # 3. Create an Alert
            alert = Alert(
                id=uuid.uuid4(),
                anomaly_id=anomaly_id,
                created_at=datetime.datetime.now(datetime.timezone.utc),
                title="Critical CPU Load Elevated on workstation-demo",
                description="The CPU usage exceeded 85% with an anomaly score of 0.92.",
                status="open",
                notified=True
            )
            session.add(alert)

            await session.commit()
            print("Database seeding completed successfully.")
        except Exception as e:
            await session.rollback()
            print(f"Error during seeding: {e}")

if __name__ == "__main__":
    asyncio.run(seed())
