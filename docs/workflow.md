# AEGIS Observability Data Workflow
===================================

This document details the lifecycle of observability metrics, from hardware collection to ML detection, decision, alerts, and dashboard visualizations.

```mermaid
sequenceDiagram
    participant Machine as Local System (psutil)
    participant Collector as Standalone Collector Process
    participant Backend as FastAPI Backend (/telemetry/ingest)
    participant DB as PostgreSQL Database
    participant ML as ML Engine (Isolation Forest/XGBoost)
    participant Decision as Decision Support Engine
    participant Alert as Alert Dispatcher
    participant Frontend as React Dashboard

    loop Every Polling Interval (e.g. 5 seconds)
        Machine->>Collector: Raw metrics (CPU, Memory, Disk, Net)
        Collector->>Collector: Normalize raw metrics via TelemetryAdapter
        Collector->>Backend: POST /api/v1/telemetry/ingest
        Backend->>DB: Insert MetricSnapshot Record
        Backend->>ML: Evaluate MetricSnapshot
        alt Anomaly Detected (anomaly_score > threshold)
            ML->>DB: Insert Anomaly Record (with model details)
            ML->>Decision: Evaluate Node State (aggregate active metrics)
            Decision->>Decision: Compute Composite Health Score (0-100)
            Decision->>Decision: Formulate Action Remediation Lists
            alt Severity >= threshold
                Decision->>DB: Insert Alert Record
                Decision->>Alert: Dispatch Webhook/Email
                Alert->>Frontend: Push Event Notifications (WebSockets)
            end
        end
        Frontend->>Backend: GET /api/v1/health (Poll state status)
        Frontend->>Backend: GET /api/v1/decision/health-score (Refresh gauges)
    end
```

## Step 1: Collection & Normalization
- The standalone **Collector Module** executes a loop querying `psutil` or other device logs.
- The raw payload is immediately parsed by the **Adapter** layer, mapping platform-specific representations to the standard, cross-platform `TelemetryPayload` JSON contract.

## Step 2: Ingestion & Storage
- The Collector sends the normalized payload to the backend's ingestion HTTP route.
- The route performs schema checks (using Pydantic), parses it to a database-mapped `MetricSnapshot` ORM instance, and writes it directly to PostgreSQL.

## Step 3: Anomaly Detection
- For every new snapshot, the **ML Engine** performs inference.
- Anomaly scores are calculated. If they surpass the configured detection threshold, an **Anomaly Record** is registered in the database.
- The ML Explainer module extracts local feature importance values using SHAP to highlight which metrics contributed to the elevated score.

## Step 4: Decision Support & Alerting
- The **Decision Engine** reads the current host metric state and active anomalies.
- It computes a composite **Node Health Score** and generates relevant **Remediation Tasks** based on severity thresholds.
- If it determines critical levels are breached, an **Alert** is generated, notifying dashboard operators and trigger-dispatch handlers.
