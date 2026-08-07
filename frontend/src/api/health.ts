/**
 * Health API
 * -----------
 * Functions for the /health endpoint.
 * Used by the status indicator in the dashboard header.
 */

import type { HealthResponse } from '../types/api';
import apiClient from './client';

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health');
  return data;
}
