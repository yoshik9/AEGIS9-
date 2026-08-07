/**
 * API Response Types
 * -------------------
 * TypeScript mirror of backend/app/schemas/common.py
 */

export interface APIResponse<T> {
  success: boolean;
  data: T | null;
  message: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
}

export interface ErrorDetail {
  code: string;
  message: string;
  details: Record<string, unknown> | null;
}

// ── Health types ───────────────────────────────────────────────────────────────

export type HealthStatus = 'ok' | 'degraded' | 'down';

export interface ComponentHealth {
  name: string;
  status: HealthStatus;
  latency_ms: number | null;
  detail: string | null;
}

export interface HealthResponse {
  status: HealthStatus;
  app_name: string;
  version: string;
  environment: string;
  timestamp: string;
  components: ComponentHealth[];
  uptime_seconds: number | null;
}

// ── Anomaly / Alert types ──────────────────────────────────────────────────────

export type AnomalySeverity = 'low' | 'medium' | 'high' | 'critical';

export interface Anomaly {
  id: string;
  snapshot_id: string;
  detected_at: string;
  metric_name: string;
  anomaly_score: number;
  severity: AnomalySeverity;
  explanation: string | null;
  model_version: string | null;
}

export type AlertStatus = 'open' | 'acknowledged' | 'resolved';

export interface Alert {
  id: string;
  anomaly_id: string;
  created_at: string;
  updated_at: string;
  title: string;
  description: string | null;
  status: AlertStatus;
  acknowledged_by: string | null;
  notified: boolean;
}
