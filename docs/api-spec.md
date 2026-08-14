# AEGIS REST API Specification
==============================

Detailed reference guide for all AEGIS REST API endpoints.

## Base URL
`http://localhost:8000/api/v1`

---

## 1. Health Router (`/health`)

### `GET /health`
Returns the status of all backend subsystems (e.g., database connection pool, ML inference engine).

**Response (200 OK)**:
```json
{
  "status": "ok",
  "app_name": "AEGIS",
  "version": "0.1.0",
  "environment": "development",
  "timestamp": "2026-08-11T21:00:00Z",
  "components": [
    {
      "name": "database",
      "status": "ok",
      "latency_ms": 2.1
    },
    {
      "name": "ml_inference",
      "status": "ok",
      "latency_ms": 1.2
    }
  ],
  "uptime_seconds": 3600.0
}
```

---

## 2. Telemetry Router (`/telemetry`)

### `POST /telemetry/ingest`
Ingests a single machine metric telemetry reading from the collector or client.

**Request Body**:
```json
{
  "payload": {
    "hostname": "workstation-01",
    "collected_at": "2026-08-11T21:00:00Z",
    "agent_version": "0.1.0",
    "cpu": {
      "percent": 45.2,
      "per_core": [40.0, 50.4],
      "frequency_mhz": 3200.0,
      "load_avg_1m": 1.2
    },
    "memory": {
      "total_bytes": 17179869184,
      "available_bytes": 8589934592,
      "used_bytes": 8589934592,
      "percent": 50.0
    },
    "disk": {
      "total_bytes": 500107862016,
      "used_bytes": 250053931008,
      "free_bytes": 250053931008,
      "percent": 50.0
    },
    "network": {
      "bytes_sent": 1024,
      "bytes_recv": 2048
    },
    "processes": {
      "total": 120
    }
  }
}
```

**Response (200 OK)**:
```json
{
  "success": true,
  "data": {
    "id": "8a8f15b6-7f41-4775-9c94-0cfc34fbc87a",
    "hostname": "workstation-01",
    "collected_at": "2026-08-11T21:00:00Z",
    "cpu_percent": 45.2,
    "memory_percent": 50.0,
    "disk_percent": 50.0
  }
}
```

### `GET /telemetry/history`
Query recent historical telemetry records.

**Query Parameters**:
- `limit` (int, default=50): Number of records to return.
- `hostname` (string, optional): Filter by hostname.

---

## 3. Analytics Router (`/analytics`)

### `GET /analytics/summary`
Calculates statistical summary aggregations (mean, max, std dev) for metric channels.

### `GET /analytics/forecast`
Generates time-series trend forecasting for host resource utilization.

---

## 4. Machine Learning Router (`/ml`)

### `GET /ml/status`
Returns active model metadata, model type, feature count, and warm-up status.

**Response (200 OK)**:
```json
{
  "status": "loaded",
  "model_name": "xgboost_smap",
  "model_type": "XGBoost",
  "dataset": "SMAP",
  "expected_features": 25,
  "loaded_at": "2026-08-11T21:00:00Z"
}
```

### `POST /ml/predict`
Executes real-time ML anomaly detection and computes SHAP feature attributions.

**Response (200 OK)**:
```json
{
  "is_anomaly": true,
  "anomaly_score": 0.87,
  "confidence": 0.92,
  "model_used": "XGBoost",
  "shap_explanation": {
    "base_value": 0.15,
    "feature_importances": [
      {"feature": "cpu_percent", "impact": 0.42, "value": 94.5},
      {"feature": "memory_percent", "impact": 0.30, "value": 89.2}
    ]
  }
}
```

---

## 5. Alerts Router (`/alerts`)

### `GET /alerts/`
Fetches active and historical system alerts with filtering by severity (`CRITICAL`, `WARNING`, `INFO`).

### `POST /alerts/{alert_id}/ack`
Acknowledges an active alert.

---

## 6. Decision Support Router (`/decision`)

### `GET /decision/recommendations`
Fetches composite System Health Index and active operational remediation recommendations.

**Response (200 OK)**:
```json
{
  "health_index": 72.5,
  "status": "WARNING",
  "active_issues": 1,
  "recommendations": [
    {
      "id": "rec-01",
      "severity": "WARNING",
      "title": "High Memory Utilization Detected",
      "description": "System RAM usage exceeded 85% threshold.",
      "suggested_action": "Identify memory leaking process using ps aux and restart target daemon.",
      "command": "ps aux --sort=-%mem | head -n 10",
      "estimated_impact": "Medium"
    }
  ]
}
```

---

## 7. Reports Router (`/reports`)

### `POST /reports/generate`
Triggers generation of an executive telemetry overview report in PDF or JSON format.
