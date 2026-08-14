/**
 * useSystemStatus Hook
 * ----------------------
 * Polls /ml/system-status every 15 seconds for ML platform health.
 */

import { useQuery } from '@tanstack/react-query';
import { fetchSystemStatus } from '../api/ml';
import type { SystemStatusResponse } from '../types/prediction';

export function useSystemStatus() {
  return useQuery<SystemStatusResponse, Error>({
    queryKey: ['systemStatus'],
    queryFn: fetchSystemStatus,
    refetchInterval: 15_000,
    staleTime: 10_000,
    retry: 2,
  });
}
