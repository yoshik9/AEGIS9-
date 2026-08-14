# AEGIS System Architecture Reference
======================================

This document describes the high-level system architecture of AEGIS, outlining how modules interact to deliver real-time telemetry aggregation, machine learning anomaly detection, explainable AI (SHAP) attributions, and operational decision support.

---

## Architecture Overview Diagram

```
+---------------------------------------------------------------------------------+
|                                Host System Node                                 |
|   +--------------------------+                 +----------------------------+   |
|   |  psutil Metrics Collector |  -------------> |  Standalone Ingest Daemon  |   |
|   +--------------------------+                 +----------------------------+   |
+--------------------------------------------------------------|------------------+
                                                               | HTTP POST /ingest
                                                               v
+---------------------------------------------------------------------------------+
|                               Central Backend API                               |
|   +-------------------------------------------------------------------------+   |
|   |                      FastAPI REST Application Gateway                   |   |
|   +-------------------------------------------------------------------------+   |
|          |                      |                       |               |       |
|          v                      v                       v               v       |
|   +--------------+      +---------------+       +---------------+  +---------+  |
|   | Ingest Router|      | ML Engine &   |       | Decision-     |  | Analytics|  |
|   |  /telemetry  |      | SHAP Explainer|       | Support Engine|  | Engine  |  |
|   +--------------+      +---------------+       +---------------+  +---------+  |
|          |                      |                       |               |       |
|          +----------------------+-----------+-----------+---------------+       |
|                                             v                                   |
|                               +---------------------------+                     |
|                               |  PostgreSQL / Async SQLAlchemy|                 |
|                               +---------------------------+                     |
+---------------------------------------------|-----------------------------------+
                                              | REST API / JSON
                                              v
+---------------------------------------------------------------------------------+
|                           Frontend React Client SPA                             |
|   +-------------------------------------------------------------------------+   |
|   | Visual Dashboard: Overview | Telemetry | Anomaly XAI | Decision | Alerts  |   |
|   +-------------------------------------------------------------------------+   |
+---------------------------------------------------------------------------------+
```

---

## System Submodules

### 1. Standalone Collector Daemon (`collector/`)
- Periodically harvests system performance metrics (`cpu_percent`, `memory_percent`, `disk_percent`, `network_bytes_sent`, `network_bytes_recv`, `process_count`) using `psutil`.
- Transmits telemetry payloads over HTTP POST to the backend ingest route (`/api/v1/telemetry/ingest`).

### 2. Core Backend Gateway (`backend/app/`)
- Powered by FastAPI and asynchronous Python routines.
- Mounts 7 REST API controllers under `/api/v1`:
  - `health`: Subsystem health monitoring.
  - `telemetry`: Ingestion, batch processing, and metric history querying.
  - `analytics`: Metric trends, statistical aggregation, and forecasting.
  - `ml`: Anomaly prediction, model status, and SHAP explainability.
  - `alerts`: Alert creation, retrieval, filtering, and acknowledgment lifecycle.
  - `decision`: System Health Index calculation and operational remediation recommendations.
  - `reports`: PDF and JSON telemetry report generation.

### 3. Machine Learning Engine & SHAP Explainer (`ml/`)
- Models trained on NASA MSL & SMAP telemetry datasets:
  - **Isolation Forest**: Unsupervised anomaly detection.
  - **Random Forest**: Supervised metric classification.
  - **XGBoost**: Supervised gradient boosting classifier (Primary model).
- Real-time scoring via `MLInferenceService`.
- Integrated `SHAPExplainer` provides local feature attribution force values for flagged anomalies.

### 4. Decision Support Engine (`decision/` & `app/services/decision_service.py`)
- Ingests anomaly confidence scores and metric values.
- Calculates a weighted composite **System Health Index** (0 to 100).
- Generates structured remediation recommendations with severity tags (`CRITICAL`, `WARNING`, `INFO`), step-by-step shell commands, runbook links, and estimated impact.

### 5. Analytics Engine (`analytics/`)
- Computes statistical summaries (mean, standard deviation, percentiles).
- Calculates trend direction and time-series forecasting.

### 6. Database Layer (`backend/app/db/`)
- Asynchronous PostgreSQL ORM using SQLAlchemy and `asyncpg`.
- Tables for `telemetry_logs`, `anomaly_events`, `system_alerts`, and `remediation_history`.

### 7. Frontend Client (`frontend/`)
- Built with React 18, TypeScript, Vite, Tailwind CSS, Recharts, and Zustand state store.
- Displays live telemetry charts, ML diagnostic force plots, operational runbooks, alert controls, and report downloads.
