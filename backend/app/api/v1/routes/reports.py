"""
Reports Route — Stub
---------------------
Planned endpoints for report generation and retrieval.

Reports are pre-rendered summaries (PDF / JSON) of system health over a
time window — useful for shift handovers or post-incident reviews.

Planned endpoints:
  POST /api/v1/reports/generate       — trigger a report generation job
  GET  /api/v1/reports                — list available reports
  GET  /api/v1/reports/{id}/download  — download a generated report file
"""

from fastapi import APIRouter

router = APIRouter(prefix="/reports", tags=["Reports"])

# ── Implement in Phase 6 ───────────────────────────────────────────────────────
# @router.post("/generate", ...)
# async def generate_report(hostname: str, from_ts: datetime, to_ts: datetime): ...

# @router.get("/", ...)
# async def list_reports(): ...

# @router.get("/{report_id}/download", ...)
# async def download_report(report_id: str): ...
