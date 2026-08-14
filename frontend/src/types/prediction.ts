/**
 * Prediction & ML System Types
 * -----------------------------
 * TypeScript mirror of backend/app/schemas/prediction.py
 */

export interface ModelMetadata {
  model_name: string;
  mission: string;
  f1_score: number | null;
  roc_auc: number | null;
  accuracy: number | null;
  expected_features: number | null;
  status: 'LOADED' | 'FALLBACK' | 'UNLOADED';
}

export interface PredictionResponse {
  hostname: string;
  prediction: 0 | 1;
  is_anomaly: boolean;
  anomaly_score: number;
  confidence: number;
  severity: 'low' | 'medium' | 'high' | 'critical';
  model_metadata: ModelMetadata;
  inference_time_ms: number;
  timestamp: string;
}

export interface TelemetryPredictRequest {
  hostname: string;
  telemetry: Record<string, unknown> | number[];
  timestamp?: string;
}

export interface SystemStatusResponse {
  platform_status: 'ok' | 'degraded' | 'down';
  model_status: 'LOADED' | 'FALLBACK' | 'UNLOADED';
  model_name: string | null;
  model_mission: string | null;
  model_f1_score: number | null;
  model_roc_auc: number | null;
  health_score: number | null;
  active_alerts: number;
  total_predictions_served: number;
  last_prediction_timestamp: string | null;
  uptime_seconds: number | null;
  timestamp: string;
}
