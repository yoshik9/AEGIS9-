/**
 * AlertsPanel — Section 5
 * Displays active alerts, severity, timestamp, alert description,
 * affected component, alert history, and interactive acknowledge/resolve actions.
 */

import React, { useState } from 'react';
import { useAcknowledgeAlert, useAlerts, useAlertSummary, useResolveAlert } from '../../hooks/useAlerts';
import { EmptyState } from '../common/EmptyState';
import { ErrorState } from '../common/ErrorState';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { MetricCard } from '../common/MetricCard';
import { StatusBadge } from '../common/StatusBadge';

export const AlertsPanel: React.FC = () => {
  const [statusFilter, setStatusFilter] = useState<'open' | 'acknowledged' | 'resolved' | undefined>(undefined);
  const [severityFilter, setSeverityFilter] = useState<'low' | 'medium' | 'high' | 'critical' | undefined>(undefined);
  const [operatorName, setOperatorName] = useState('Operator-1');

  const { data: alertData, isLoading, isError, refetch } = useAlerts({
    status: statusFilter,
    severity: severityFilter,
    page_size: 50,
  });

  const { data: summary } = useAlertSummary();
  const acknowledgeMutation = useAcknowledgeAlert();
  const resolveMutation = useResolveAlert();

  const alerts = alertData?.alerts ?? [];

  const handleAck = (id: string) => {
    acknowledgeMutation.mutate({
      id,
      request: { acknowledged_by: operatorName, note: 'Acknowledged via AEGIS Dashboard' },
    });
  };

  const handleResolve = (id: string) => {
    resolveMutation.mutate({
      id,
      request: { resolved_by: operatorName, resolution_note: 'Resolved via AEGIS Dashboard' },
    });
  };

  return (
    <section className="page-section" aria-labelledby="alerts-heading">
      <div className="section-header">
        <h2 className="section-title" id="alerts-heading">Alerts Lifecycle & Management</h2>
        <div className="section-header-actions">
          <input
            type="text"
            className="input-sm"
            value={operatorName}
            onChange={(e) => setOperatorName(e.target.value)}
            placeholder="Operator Name"
            title="Operator ID for actions"
          />
        </div>
      </div>

      {/* Summary KPI grid */}
      <div className="metric-grid metric-grid--4 mb-4">
        <MetricCard
          title="Total Alerts"
          value={summary?.total ?? 0}
          accentColor="#3b82f6"
        />
        <MetricCard
          title="Open Alerts"
          value={summary?.open ?? 0}
          accentColor="#ef4444"
        />
        <MetricCard
          title="Acknowledged"
          value={summary?.acknowledged ?? 0}
          accentColor="#f59e0b"
        />
        <MetricCard
          title="Resolved"
          value={summary?.resolved ?? 0}
          accentColor="#10b981"
        />
      </div>

      {/* Filters */}
      <div className="card mb-4">
        <div className="card-body flex-between">
          <div className="filter-group">
            <span className="filter-label">Status:</span>
            <button
              className={`filter-btn ${statusFilter === undefined ? 'filter-btn--active' : ''}`}
              onClick={() => setStatusFilter(undefined)}
            >
              ALL
            </button>
            {(['open', 'acknowledged', 'resolved'] as const).map((s) => (
              <button
                key={s}
                className={`filter-btn ${statusFilter === s ? 'filter-btn--active' : ''}`}
                onClick={() => setStatusFilter(s)}
              >
                {s.toUpperCase()}
              </button>
            ))}
          </div>

          <div className="filter-group">
            <span className="filter-label">Severity:</span>
            <button
              className={`filter-btn ${severityFilter === undefined ? 'filter-btn--active' : ''}`}
              onClick={() => setSeverityFilter(undefined)}
            >
              ALL
            </button>
            {(['low', 'medium', 'high', 'critical'] as const).map((sev) => (
              <button
                key={sev}
                className={`filter-btn ${severityFilter === sev ? 'filter-btn--active' : ''}`}
                onClick={() => setSeverityFilter(sev)}
              >
                {sev.toUpperCase()}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Alerts Table */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Alert History & Actions</h3>
          <span className="card-subtitle">{alerts.length} alerts matching filter</span>
        </div>
        <div className="card-body p-0">
          {isLoading && <LoadingSpinner label="Loading alerts..." />}
          {isError && (
            <ErrorState
              title="Failed to load alerts"
              message="Could not connect to alert management service."
              onRetry={() => refetch()}
            />
          )}

          {!isLoading && !isError && alerts.length === 0 && (
            <EmptyState title="No active alerts" message="No alerts match the selected criteria." />
          )}

          {!isLoading && !isError && alerts.length > 0 && (
            <div className="table-wrapper">
              <table className="data-table" aria-label="Alerts table">
                <thead>
                  <tr>
                    <th>Title & Description</th>
                    <th>Component / Metric</th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Created At</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {alerts.map((alert) => (
                    <tr key={alert.id}>
                      <td>
                        <div className="font-bold">{alert.title}</div>
                        <div className="text-muted text-sm">{alert.description || 'No detailed description.'}</div>
                      </td>
                      <td>
                        <div>{alert.hostname || 'System Wide'}</div>
                        <span className="text-muted text-sm">{alert.metric_name || 'Telemetry Anomaly'}</span>
                      </td>
                      <td><StatusBadge value={alert.severity} size="sm" /></td>
                      <td><StatusBadge value={alert.status} size="sm" /></td>
                      <td className="td-mono td-sm">
                        {new Date(alert.created_at).toLocaleString()}
                      </td>
                      <td>
                        <div className="flex-gap-sm">
                          {alert.status === 'open' && (
                            <button
                              className="btn btn-secondary btn-sm"
                              onClick={() => handleAck(alert.id)}
                              disabled={acknowledgeMutation.isPending}
                            >
                              Ack
                            </button>
                          )}
                          {alert.status !== 'resolved' && (
                            <button
                              className="btn btn-primary btn-sm"
                              onClick={() => handleResolve(alert.id)}
                              disabled={resolveMutation.isPending}
                            >
                              Resolve
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </section>
  );
};
