/**
 * useModelComparison Hook
 * ------------------------
 * Fetches model comparison report and best model metadata.
 */

import { useQuery } from '@tanstack/react-query';
import { fetchBestModel, fetchModelComparison } from '../api/reports';
import type { BestModelMetadata, ModelComparisonResponse } from '../types/reports';

export function useModelComparison() {
  return useQuery<ModelComparisonResponse, Error>({
    queryKey: ['modelComparison'],
    queryFn: fetchModelComparison,
    staleTime: 300_000, // static data — cached for 5 minutes
    retry: 2,
  });
}

export function useBestModel() {
  return useQuery<BestModelMetadata, Error>({
    queryKey: ['bestModel'],
    queryFn: fetchBestModel,
    staleTime: 300_000,
    retry: 2,
  });
}
