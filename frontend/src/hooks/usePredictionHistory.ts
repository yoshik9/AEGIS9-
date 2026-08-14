/**
 * usePredictionHistory Hook
 * --------------------------
 * Fetches prediction history records from the backend reports endpoint.
 */

import { useQuery } from '@tanstack/react-query';
import { fetchPredictionHistory } from '../api/reports';
import type { PredictionHistoryResponse } from '../types/reports';

export function usePredictionHistory(limit = 500, mission?: 'MSL' | 'SMAP') {
  return useQuery<PredictionHistoryResponse, Error>({
    queryKey: ['predictionHistory', limit, mission],
    queryFn: () => fetchPredictionHistory(limit, mission),
    staleTime: 60_000, // static data — only refetch on explicit demand
    retry: 2,
  });
}
