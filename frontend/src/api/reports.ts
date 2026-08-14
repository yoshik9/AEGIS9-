/**
 * Reports API
 * ------------
 * Functions for the /reports endpoints that serve pre-generated pipeline outputs.
 */

import type {
  BestModelMetadata,
  ModelComparisonResponse,
  PredictionHistoryResponse,
  ReportFilesResponse,
} from '../types/reports';
import apiClient from './client';

export async function fetchPredictionHistory(
  limit = 500,
  mission?: 'MSL' | 'SMAP',
): Promise<PredictionHistoryResponse> {
  const { data } = await apiClient.get<PredictionHistoryResponse>('/reports/prediction-history', {
    params: { limit, mission },
  });
  return data;
}

export async function fetchModelComparison(): Promise<ModelComparisonResponse> {
  const { data } = await apiClient.get<ModelComparisonResponse>('/reports/model-comparison');
  return data;
}

export async function fetchBestModel(): Promise<BestModelMetadata> {
  const { data } = await apiClient.get<BestModelMetadata>('/reports/best-model');
  return data;
}

export async function fetchReportFiles(): Promise<ReportFilesResponse> {
  const { data } = await apiClient.get<ReportFilesResponse>('/reports/files');
  return data;
}
