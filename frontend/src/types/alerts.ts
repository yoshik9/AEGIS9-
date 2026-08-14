/**
 * Alert Types
 * -----------
 * TypeScript mirror of backend/app/schemas/alert.py
 */

export type AlertSeverity = 'low' | 'medium' | 'high' | 'critical';
export type AlertStatus = 'open' | 'acknowledged' | 'resolved';

export interface AlertResponse {
  id: string;
  title: string;
  description: string | null;
  severity: AlertSeverity;
  status: AlertStatus;
  hostname: string | null;
  metric_name: string | null;
  anomaly_score: number | null;
  source: string;
  acknowledged_by: string | null;
  resolved_by: string | null;
  resolution_note: string | null;
  extra: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface AlertSummaryResponse {
  total: number;
  open: number;
  acknowledged: number;
  resolved: number;
  by_severity: Record<AlertSeverity, number>;
  most_recent: AlertResponse | null;
  generated_at: string;
}

export interface AlertListResponse {
  alerts: AlertResponse[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
}

export interface AlertAcknowledgeRequest {
  acknowledged_by: string;
  note?: string;
}

export interface AlertResolveRequest {
  resolved_by: string;
  resolution_note?: string;
}

export interface AlertCreateRequest {
  title: string;
  description?: string;
  severity?: AlertSeverity;
  hostname?: string;
  metric_name?: string;
  anomaly_score?: number;
  source?: string;
  extra?: Record<string, unknown>;
}
