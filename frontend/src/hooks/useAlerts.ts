/**
 * useAlerts Hook
 * ---------------
 * Fetches alert list and alert summary.
 * Exposes mutation helpers for acknowledge / resolve actions.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  acknowledgeAlert,
  fetchAlertSummary,
  fetchAlerts,
  resolveAlert,
} from '../api/alerts';
import type { AlertListParams } from '../api/alerts';
import type { AlertAcknowledgeRequest, AlertResolveRequest } from '../types/alerts';

export function useAlerts(params: AlertListParams = {}) {
  return useQuery({
    queryKey: ['alerts', params],
    queryFn: () => fetchAlerts(params),
    refetchInterval: 20_000,
    staleTime: 10_000,
    retry: 2,
  });
}

export function useAlertSummary() {
  return useQuery({
    queryKey: ['alertSummary'],
    queryFn: fetchAlertSummary,
    refetchInterval: 15_000,
    staleTime: 10_000,
    retry: 2,
  });
}

export function useAcknowledgeAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, request }: { id: string; request: AlertAcknowledgeRequest }) =>
      acknowledgeAlert(id, request),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
      queryClient.invalidateQueries({ queryKey: ['alertSummary'] });
    },
  });
}

export function useResolveAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, request }: { id: string; request: AlertResolveRequest }) =>
      resolveAlert(id, request),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
      queryClient.invalidateQueries({ queryKey: ['alertSummary'] });
    },
  });
}
