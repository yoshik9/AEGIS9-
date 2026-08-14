/**
 * SystemOverview — Section 1
 * KPI cards showing overall system state from /ml/system-status and /alerts/summary.
 */

import React from 'react';
import { useAlertSummary } from '../../hooks/useAlerts';
import { useHealth } from '../../hooks/useHealth';
import { useSystemStatus } from '../../hooks/useSystemStatus';
import { ErrorState } from '../common/ErrorState';
import { MetricCard } from '../common/MetricCard';
import { StatusBadge } from '../common/StatusBadge';

export const SystemOverview: React.FC = () => {
  const { data: health, isLoading: healthLoading, isError: healthError, refetch: refetchHealth } = useHealth();
  const { data: status, isLoading: statusLoading, isError: statusError, refetch: refetchStatus } = useSystemStatus();
  const { data: alertSummary, isLoading: alertLoading } = useAlertSummary();

  const loading = healthLoading || statusLoading;

  if (healthError && statusError) {
    return (
      <ErrorState
        title="Backend Unreachable"
        message="Cannot connect to the AEGIS backend. Make sure the FastAPI server is running on port 8000."
        onRetry={() => { refetchHealth(); refetchStatus(); }}
      />
    );
  }

  const healthScore = status?.health_score ?? null;
  const healthScoreDisplay = healthScore !== null ? `${healthScore.toFixed(1)}` : '—';

  const uptime = status?.uptime_seconds;
  const uptimeLabel = uptime !== undefined && uptime !== null
    ? uptime < 3600
      ? `${Math.floor(uptime / 60)}m uptime`
      : `${(uptime / 3600).toFixed(1)}h uptime`
    : undefined;

  return (
    <section className="page-section" aria-labelledby="overview-heading">
      <div className="section-header">
        <h2 className="section-title" id="overview-heading">System Overview</h2>
        <div className="section-header-meta">
          {status && (
            <StatusBadge value={status.platform_status} size="sm" />
          )}
          <span className="section-last-updated">
            {status ? `Last: ${new Date(status.timestamp).toLocaleTimeString()}` : 'Loading…'}
          </span>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="metric-grid metric-grid--6">
        <MetricCard
          title="Platform Status"
          value={status?.platform_status?.toUpperCase() ?? '—'}
          loading={loading}
          accentColor={
            status?.platform_status === 'ok' ? '#10b981'
              : status?.platform_status === 'degraded' ? '#f59e0b'
              : '#ef4444'
          }
        />
        <MetricCard
          title="Health Score"
          value={healthScoreDisplay}
          subtitle={status ? undefined : 'Computed from decision engine'}
          loading={statusLoading}
          accentColor="#3b82f6"
          trendLabel={healthScore !== null
            ? healthScore >= 70 ? 'Healthy' : healthScore >= 50 ? 'Degraded' : 'Critical'
            : undefined}
          trend={healthScore !== null
            ? healthScore >= 70 ? 'up' : 'down'
            : 'neutral'}
        />
        <MetricCard
          title="Active Mission"
          value={status?.model_mission ?? '—'}
          subtitle={status?.model_name ? `Model: ${status.model_name}` : undefined}
          loading={statusLoading}
          accentColor="#8b5cf6"
        />
        <MetricCard
          title="Predictions Served"
          value={status?.total_predictions_served.toLocaleString() ?? '—'}
          subtitle={uptimeLabel}
          loading={statusLoading}
          accentColor="#06b6d4"
        />
        <MetricCard
          title="Active Alerts"
          value={alertSummary?.open ?? (alertLoading ? '…' : '—')}
          subtitle={alertSummary ? `${alertSummary.total} total` : undefined}
          loading={alertLoading}
          accentColor={alertSummary && alertSummary.open > 0 ? '#ef4444' : '#10b981'}
          trend={alertSummary?.open === 0 ? 'up' : 'down'}
          trendLabel={alertSummary?.open === 0 ? 'All clear' : `${alertSummary?.open} open`}
        />
        <MetricCard
          title="Selected ML Model"
          value={status?.model_status ?? '—'}
          subtitle={`${status?.model_name ?? '—'} — ${status?.model_mission ?? '—'}`}
          loading={statusLoading}
          accentColor={status?.model_status === 'LOADED' ? '#10b981' : '#f59e0b'}
        />
      </div>

      {/* Component Health */}
      {health && health.components && health.components.length > 0 && (
        <div className="card mt-4">
          <div className="card-header">
            <h3 className="card-title">Component Health Summary</h3>
          </div>
          <div className="card-body">
            <div className="component-health-grid">
              {health.components.map((comp) => (
                <div key={comp.name} className="component-health-item">
                  <span className="component-health-name">{comp.name}</span>
                  <StatusBadge value={comp.status} size="sm" />
                  {comp.latency_ms !== null && (
                    <span className="component-health-latency">{comp.latency_ms}ms</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ML Model Info */}
      {status && (
        <div className="card mt-4">
          <div className="card-header">
            <h3 className="card-title">ML Model Details</h3>
          </div>
          <div className="card-body">
            <div className="info-grid">
              <div className="info-item">
                <span className="info-label">Model</span>
                <span className="info-value">{status.model_name ?? '—'}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Mission</span>
                <span className="info-value">{status.model_mission ?? '—'}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Status</span>
                <StatusBadge value={status.model_status} size="sm" />
              </div>
              <div className="info-item">
                <span className="info-label">F1 Score</span>
                <span className="info-value info-mono">
                  {status.model_f1_score !== null ? (status.model_f1_score * 100).toFixed(1) + '%' : '—'}
                </span>
              </div>
              <div className="info-item">
                <span className="info-label">ROC-AUC</span>
                <span className="info-value info-mono">
                  {status.model_roc_auc !== null ? (status.model_roc_auc * 100).toFixed(1) + '%' : '—'}
                </span>
              </div>
              <div className="info-item">
                <span className="info-label">Last Prediction</span>
                <span className="info-value info-mono">
                  {status.last_prediction_timestamp
                    ? new Date(status.last_prediction_timestamp).toLocaleTimeString()
                    : 'None yet'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
};
