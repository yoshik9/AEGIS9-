/**
 * useHealth Hook
 * ---------------
 * Polls the /health endpoint every 30 seconds and exposes the result.
 * Uses TanStack Query for caching, background refetching, and loading states.
 *
 * Usage:
 *   const { data, isLoading, isError } = useHealth();
 */

import { useQuery } from '@tanstack/react-query';
import { fetchHealth } from '../api/health';
import type { HealthResponse } from '../types/api';

export function useHealth() {
  return useQuery<HealthResponse, Error>({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 30_000, // poll every 30 seconds
    staleTime: 15_000,
    retry: 2,
  });
}
