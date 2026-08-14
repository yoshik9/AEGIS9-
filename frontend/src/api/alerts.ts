/**
 * Alerts API
 * -----------
 * Functions for the /alerts endpoints.
 */

import type {
  AlertAcknowledgeRequest,
  AlertCreateRequest,
  AlertListResponse,
  AlertResolveRequest,
  AlertResponse,
  AlertSummaryResponse,
} from '../types/alerts';
import apiClient from './client';

export interface AlertListParams {
  status?: 'open' | 'acknowledged' | 'resolved';
  severity?: 'low' | 'medium' | 'high' | 'critical';
  hostname?: string;
  page?: number;
  page_size?: number;
}

export async function fetchAlerts(params: AlertListParams = {}): Promise<AlertListResponse> {
  const { data } = await apiClient.get<AlertListResponse>('/alerts', { params });
  return data;
}

export async function fetchAlertSummary(): Promise<AlertSummaryResponse> {
  const { data } = await apiClient.get<AlertSummaryResponse>('/alerts/summary');
  return data;
}

export async function fetchAlert(alertId: string): Promise<AlertResponse> {
  const { data } = await apiClient.get<AlertResponse>(`/alerts/${alertId}`);
  return data;
}

export async function createAlert(request: AlertCreateRequest): Promise<AlertResponse> {
  const { data } = await apiClient.post<AlertResponse>('/alerts', request);
  return data;
}

export async function acknowledgeAlert(
  alertId: string,
  request: AlertAcknowledgeRequest,
): Promise<AlertResponse> {
  const { data } = await apiClient.patch<AlertResponse>(`/alerts/${alertId}/ack`, request);
  return data;
}

export async function resolveAlert(
  alertId: string,
  request: AlertResolveRequest,
): Promise<AlertResponse> {
  const { data } = await apiClient.patch<AlertResponse>(`/alerts/${alertId}/resolve`, request);
  return data;
}
