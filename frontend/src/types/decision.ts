/**
 * Decision Support Types
 * -----------------------
 * TypeScript mirror of backend/app/schemas/decision.py
 */

export interface SeverityLevel {
  metric_name: string;
  value: number;
  anomaly_score: number;
  severity: 'low' | 'medium' | 'high' | 'critical';
  description: string;
}

export interface RecommendationItem {
  action: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  description: string;
  target_metric: string | null;
}

export interface HealthScoreResponse {
  hostname: string;
  health_score: number;
  health_label: string;
  overall_severity: 'low' | 'medium' | 'high' | 'critical';
  severity_breakdown: SeverityLevel[];
  recommendations: RecommendationItem[];
  anomaly_adjusted: boolean;
  evaluated_anomalies_count: number;
  timestamp: string;
}

export interface HealthScoreRequest {
  hostname?: string;
  cpu_percent: number;
  memory_percent: number;
  disk_percent: number;
  anomaly_score?: number;
  active_anomalies?: Record<string, unknown>[];
}

export interface CorrelationResponse {
  hostname: string;
  metric_a_name: string;
  metric_b_name: string;
  pearson_coefficient: number;
  correlation_label: string;
  interpretation: string;
  samples_used: number;
  timestamp: string;
}
