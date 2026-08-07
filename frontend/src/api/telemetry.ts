/**
 * Telemetry API — Stub
 * ---------------------
 * Will be implemented when the telemetry backend routes are ready.
 */

import type { TelemetrySnapshotResponse } from '../types/telemetry';
import apiClient from './client';

// export async function fetchLatestMetrics(): Promise<TelemetrySnapshotResponse[]> {
//   const { data } = await apiClient.get<TelemetrySnapshotResponse[]>('/telemetry/latest');
//   return data;
// }

// export async function fetchMetricHistory(hostname: string, limit = 100): Promise<TelemetrySnapshotResponse[]> {
//   const { data } = await apiClient.get<TelemetrySnapshotResponse[]>('/telemetry/history', {
//     params: { hostname, limit },
//   });
//   return data;
// }
