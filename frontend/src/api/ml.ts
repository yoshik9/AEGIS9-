/**
 * ML API
 * -------
 * Functions for the /ml endpoints.
 * - fetchSystemStatus: poll for ML model & platform health
 * - runPrediction: POST telemetry to get an anomaly prediction
 */

import type { PredictionResponse, SystemStatusResponse, TelemetryPredictRequest } from '../types/prediction';
import apiClient from './client';

export async function fetchSystemStatus(): Promise<SystemStatusResponse> {
  const { data } = await apiClient.get<SystemStatusResponse>('/ml/system-status');
  return data;
}

export async function runPrediction(payload: TelemetryPredictRequest): Promise<PredictionResponse> {
  const { data } = await apiClient.post<PredictionResponse>('/ml/predict', payload);
  return data;
}
