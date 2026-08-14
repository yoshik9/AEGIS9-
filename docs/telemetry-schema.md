# AEGIS Canonical Telemetry Schema Specification
===================================================

The canonical JSON dictionary contract representing observability data schemas, guaranteeing type synchronization from collector daemons through backend Pydantic validation down to frontend React representations.

---

## Single Telemetry Payload (`TelemetryPayload`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "TelemetryPayload",
  "type": "object",
  "properties": {
    "hostname": { "type": "string" },
    "collected_at": { "type": "string", "format": "date-time" },
    "agent_version": { "type": "string" },
    "cpu": {
      "type": "object",
      "properties": {
        "percent": { "type": "number", "minimum": 0, "maximum": 100 },
        "per_core": { "type": "array", "items": { "type": "number" } },
        "frequency_mhz": { "type": ["number", "null"] },
        "load_avg_1m": { "type": ["number", "null"] }
      },
      "required": ["percent"]
    },
    "memory": {
      "type": "object",
      "properties": {
        "total_bytes": { "type": "integer" },
        "available_bytes": { "type": "integer" },
        "used_bytes": { "type": "integer" },
        "percent": { "type": "number", "minimum": 0, "maximum": 100 }
      },
      "required": ["total_bytes", "available_bytes", "used_bytes", "percent"]
    },
    "disk": {
      "type": "object",
      "properties": {
        "total_bytes": { "type": "integer" },
        "used_bytes": { "type": "integer" },
        "free_bytes": { "type": "integer" },
        "percent": { "type": "number", "minimum": 0, "maximum": 100 }
      },
      "required": ["total_bytes", "used_bytes", "free_bytes", "percent"]
    },
    "network": {
      "type": "object",
      "properties": {
        "bytes_sent": { "type": "integer" },
        "bytes_recv": { "type": "integer" }
      },
      "required": ["bytes_sent", "bytes_recv"]
    },
    "processes": {
      "type": "object",
      "properties": {
        "total": { "type": "integer" }
      },
      "required": ["total"]
    }
  },
  "required": ["hostname", "collected_at", "cpu", "memory", "disk", "network", "processes"]
}
```

---

## Batch Ingest Payload (`TelemetryBatchPayload`)

```json
{
  "title": "TelemetryBatchPayload",
  "type": "object",
  "properties": {
    "batch_id": { "type": "string" },
    "items": {
      "type": "array",
      "items": { "$ref": "#/properties/TelemetryPayload" }
    }
  },
  "required": ["items"]
}
```
