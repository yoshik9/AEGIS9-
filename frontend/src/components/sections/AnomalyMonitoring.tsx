/**
 * AnomalyMonitoring — Section 3
 * Displays current anomaly/prediction status and a history table
 * from the prediction_history.json pipeline output.
 */

import React, { useState } from 'react';
import { usePredictionHistory } from '../../hooks/usePredictionHistory';
import { EmptyState } from '../common/EmptyState';
import { ErrorState } from '../common/ErrorState';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { StatusBadge } from '../common/StatusBadge';

export const AnomalyMonitoring: React.FC = () => {
  const [page, setPage] = useState(0);
  const PAGE_SIZE = 15;

  const { data, isLoading, isError, refetch } = usePredictionHistory(500);
  const records = data?.records ?? [];

  // Latest record for "current" status panel
  const latest = records[0];

  // Anomaly-only records for history table
  const anomalyRecords = records.filter((r) => r.prediction === 1);

  const pageRecords = anomalyRecords.slice(page * PAGE_SIZE, page * PAGE_SIZE + PAGE_SIZE);
  const totalPages = Math.ceil(anomalyRecords.length / PAGE_SIZE);

  // Summary stats
  const anomalyCount = records.filter((r) => r.prediction === 1).length;
  const normalCount = records.length - anomalyCount;
  const avgConfidence = records.length
    ? (records.reduce((s, r) => s + r.confidence, 0) / records.length * 100).toFixed(1)
    : '—';
  const avgInferenceMs = records.length
    ? (records.reduce((s, r) => s + r.inference_time_ms, 0) / records.length).toFixed(2)
    : '—';

  if (isLoading) return <LoadingSpinner label="Loading anomaly data…" />;
  if (isError) return (
    <ErrorState
      title="Failed to load anomaly data"
      message="Could not fetch prediction history from backend."
      onRetry={() => refetch()}
    />
  );

  return (
    <section className="page-section" aria-labelledby="anomaly-heading">
      <div className="section-header">
        <h2 className="section-title" id="anomaly-heading">Anomaly & Prediction Monitoring</h2>
        <span className="section-meta-inline">
          {records.length} records · {anomalyCount} anomalies
        </span>
      </div>

      {/* Summary KPI row */}
      <div className="metric-grid metric-grid--4 mb-4">
        <div className="metric-card" style={{ borderLeftColor: '#ef4444' }}>
          <div className="metric-card-header">
            <span className="metric-card-title">Anomalies Detected</span>
          </div>
          <div className="metric-card-value">{anomalyCount.toLocaleString()}</div>
          <div className="metric-card-footer">
            <span className="metric-card-subtitle">
              {records.length ? ((anomalyCount / records.length) * 100).toFixed(1) : '—'}% of total
            </span>
          </div>
        </div>
        <div className="metric-card" style={{ borderLeftColor: '#10b981' }}>
          <div className="metric-card-header">
            <span className="metric-card-title">Normal Readings</span>
          </div>
          <div className="metric-card-value">{normalCount.toLocaleString()}</div>
          <div className="metric-card-footer">
            <span className="metric-card-subtitle">
              {records.length ? ((normalCount / records.length) * 100).toFixed(1) : '—'}% of total
            </span>
          </div>
        </div>
        <div className="metric-card" style={{ borderLeftColor: '#3b82f6' }}>
          <div className="metric-card-header">
            <span className="metric-card-title">Avg Confidence</span>
          </div>
          <div className="metric-card-value">{avgConfidence}%</div>
        </div>
        <div className="metric-card" style={{ borderLeftColor: '#06b6d4' }}>
          <div className="metric-card-header">
            <span className="metric-card-title">Avg Inference</span>
          </div>
          <div className="metric-card-value">{avgInferenceMs} ms</div>
        </div>
      </div>

      {/* Latest prediction */}
      {latest && (
        <div className="card mb-4">
          <div className="card-header">
            <h3 className="card-title">Latest Pipeline Prediction</h3>
            <StatusBadge value={latest.prediction === 1 ? 'anomaly' : 'normal'} />
          </div>
          <div className="card-body">
            <div className="info-grid">
              <div className="info-item">
                <span className="info-label">Telemetry ID</span>
                <span className="info-value info-mono">{latest.telemetry_id}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Mission</span>
                <span className="info-value">{latest.mission}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Prediction</span>
                <StatusBadge value={latest.prediction === 1 ? 'anomaly' : 'normal'} size="sm" />
              </div>
              <div className="info-item">
                <span className="info-label">Confidence</span>
                <span className="info-value info-mono">{(latest.confidence * 100).toFixed(1)}%</span>
              </div>
              <div className="info-item">
                <span className="info-label">Anomaly Score</span>
                <span className="info-value info-mono">{(latest.anomaly_score * 100).toFixed(1)}%</span>
              </div>
              <div className="info-item">
                <span className="info-label">Severity</span>
                <StatusBadge value={latest.severity} size="sm" />
              </div>
              <div className="info-item">
                <span className="info-label">Health Score</span>
                <span className="info-value info-mono">{latest.health_score.toFixed(1)}</span>
              </div>
              <div className="info-item">
                <span className="info-label">Inference Time</span>
                <span className="info-value info-mono">{latest.inference_time_ms.toFixed(2)} ms</span>
              </div>
              <div className="info-item">
                <span className="info-label">Timestamp</span>
                <span className="info-value info-mono">
                  {new Date(latest.timestamp).toLocaleString()}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Anomaly history table */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Anomaly History</h3>
          <span className="card-subtitle">{anomalyCount} detected anomalies</span>
        </div>
        <div className="card-body p-0">
          {anomalyRecords.length === 0 ? (
            <EmptyState title="No anomalies detected" message="All pipeline predictions were classified as normal." />
          ) : (
            <>
              <div className="table-wrapper">
                <table className="data-table" aria-label="Anomaly history">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Telemetry ID</th>
                      <th>Mission</th>
                      <th>Anomaly Score</th>
                      <th>Confidence</th>
                      <th>Severity</th>
                      <th>Timestamp</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pageRecords.map((r, i) => (
                      <tr key={r.telemetry_id}>
                        <td className="td-sm td-mono">{page * PAGE_SIZE + i + 1}</td>
                        <td className="td-mono">{r.telemetry_id}</td>
                        <td>
                          <span className={`mission-badge mission-badge--${r.mission.toLowerCase()}`}>
                            {r.mission}
                          </span>
                        </td>
                        <td className="td-mono">{(r.anomaly_score * 100).toFixed(1)}%</td>
                        <td className="td-mono">{(r.confidence * 100).toFixed(1)}%</td>
                        <td><StatusBadge value={r.severity} size="sm" /></td>
                        <td className="td-mono td-sm">
                          {new Date(r.timestamp).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="pagination">
                <button className="btn btn-secondary btn-sm" disabled={page === 0} onClick={() => setPage((p) => p - 1)} id="anomaly-prev-btn">← Prev</button>
                <span className="pagination-info">Page {page + 1} of {totalPages}</span>
                <button className="btn btn-secondary btn-sm" disabled={page >= totalPages - 1} onClick={() => setPage((p) => p + 1)} id="anomaly-next-btn">Next →</button>
              </div>
            </>
          )}
        </div>
      </div>
    </section>
  );
};
