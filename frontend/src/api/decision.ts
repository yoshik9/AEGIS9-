/**
 * Decision Support API
 * ---------------------
 * Functions for the /decision endpoints.
 */

import type {
  CorrelationResponse,
  HealthScoreRequest,
  HealthScoreResponse,
  RecommendationItem,
} from '../types/decision';
import apiClient from './client';

export async function computeHealthScore(request: HealthScoreRequest): Promise<HealthScoreResponse> {
  const { data } = await apiClient.post<HealthScoreResponse>('/decision/health-score', request);
  return data;
}

export async function fetchRecommendations(
  metricName: string,
  severity: string,
): Promise<RecommendationItem[]> {
  const { data } = await apiClient.get<RecommendationItem[]>('/decision/recommendations', {
    params: { metric_name: metricName, severity },
  });
  return data;
}

export interface CorrelationRequest {
  hostname?: string;
  metric_a_name: string;
  metric_b_name: string;
  metric_a_values: number[];
  metric_b_values: number[];
}

export async function computeCorrelation(request: CorrelationRequest): Promise<CorrelationResponse> {
  const { data } = await apiClient.post<CorrelationResponse>('/decision/correlations', request);
  return data;
}
