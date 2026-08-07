# AEGIS REST API Specification
==============================

Detailed reference guide for API endpoints.

## Base URL
`http://localhost:8000/api/v1`

---

## 1. Health Endpoint
### `GET /health`
Returns the status of all backend subsystems (e.g. database connections, storage layers).

**Response (200 OK)**:
```json
{
  "status": "ok",
  "app_name": "AEGIS",
  "version": "0.1.0",
  "environment": "development",
  "timestamp": "2026-08-03T06:00:00Z",
  "components": [
    {
      "name": "database",
      "status": "ok",
      "latency_ms": 2.1
    }
  ],
  "uptime_seconds": 120.5
}
```

---

## 2. Telemetry Endpoints
### `POST /telemetry/ingest`
Ingests a single machine metric telemetry reading from the standalone collector.

**Request Body**:
```json
{
  "payload": {
    "hostname": "workstation-01",
    "collected_at": "2026-08-03T06:00:00Z",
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
    "collected_at": "2026-08-03T06:00:00Z",
    "cpu_percent": 45.2,
    "memory_percent": 50.0,
    "disk_percent": 50.0
  }
}
```
