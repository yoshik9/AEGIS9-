/**
 * LiveTelemetry — Section 2
 * Table of prediction history records used as telemetry proxy.
 * Supports mission filter (MSL / SMAP) and auto-refresh.
 */

import React, { useState } from 'react';
import { usePredictionHistory } from '../../hooks/usePredictionHistory';
import { EmptyState } from '../common/EmptyState';
import { ErrorState } from '../common/ErrorState';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { StatusBadge } from '../common/StatusBadge';

type MissionFilter = 'ALL' | 'MSL' | 'SMAP';

export const LiveTelemetry: React.FC = () => {
  const [missionFilter, setMissionFilter] = useState<MissionFilter>('ALL');
  const [page, setPage] = useState(0);
  const PAGE_SIZE = 20;

  const mission = missionFilter === 'ALL' ? undefined : missionFilter;
  const { data, isLoading, isError, refetch, isFetching } = usePredictionHistory(500, mission);

  const records = data?.records ?? [];
  const totalPages = Math.ceil(records.length / PAGE_SIZE);
  const pageRecords = records.slice(page * PAGE_SIZE, page * PAGE_SIZE + PAGE_SIZE);

  return (
    <section className="page-section" aria-labelledby="telemetry-heading">
      <div className="section-header">
        <h2 className="section-title" id="telemetry-heading">Live Telemetry</h2>
        <div className="section-header-actions">
          {/* Mission filter */}
          <div className="filter-group" role="group" aria-label="Mission filter">
            {(['ALL', 'MSL', 'SMAP'] as MissionFilter[]).map((m) => (
              <button
                key={m}
                id={`mission-filter-${m.toLowerCase()}`}
                className={`filter-btn ${missionFilter === m ? 'filter-btn--active' : ''}`}
                onClick={() => { setMissionFilter(m); setPage(0); }}
              >
                {m}
              </button>
            ))}
          </div>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => refetch()}
            disabled={isFetching}
            id="telemetry-refresh-btn"
          >
            {isFetching ? 'Refreshing…' : 'Refresh Data'}
          </button>
        </div>
      </div>

      {/* Summary */}
      {data && (
        <p className="section-meta">
          Showing <strong>{records.length}</strong> telemetry records
          {missionFilter !== 'ALL' && ` for mission ${missionFilter}`}.
        </p>
      )}

      {isLoading && <LoadingSpinner label="Loading telemetry records…" />}
      {isError && (
        <ErrorState
          title="Failed to load telemetry"
          message="Could not fetch telemetry records. Ensure the backend reports endpoint is active."
          onRetry={() => refetch()}
        />
      )}

      {!isLoading && !isError && records.length === 0 && (
        <EmptyState
          title="No telemetry records"
          message={`No records found for mission filter: ${missionFilter}.`}
        />
      )}

      {!isLoading && !isError && pageRecords.length > 0 && (
        <div className="card">
          <div className="table-wrapper">
            <table className="data-table" aria-label="Telemetry records">
              <thead>
                <tr>
                  <th>Telemetry ID</th>
                  <th>Mission</th>
                  <th>Timestamp</th>
                  <th>Anomaly Score</th>
                  <th>Health Score</th>
                  <th>Confidence</th>
                  <th>Severity</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {pageRecords.map((r) => (
                  <tr key={r.telemetry_id}>
                    <td className="td-mono">{r.telemetry_id}</td>
                    <td>
                      <span className={`mission-badge mission-badge--${r.mission.toLowerCase()}`}>
                        {r.mission}
                      </span>
                    </td>
                    <td className="td-mono td-sm">
                      {new Date(r.timestamp).toLocaleString()}
                    </td>
                    <td>
                      <div className="score-bar-container">
                        <div
                          className="score-bar"
                          style={{
                            width: `${(r.anomaly_score * 100).toFixed(0)}%`,
                            background: r.anomaly_score >= 0.75 ? '#ef4444'
                              : r.anomaly_score >= 0.5 ? '#f59e0b'
                              : '#10b981',
                          }}
                        />
                        <span className="score-label">{(r.anomaly_score * 100).toFixed(1)}%</span>
                      </div>
                    </td>
                    <td className="td-mono">{r.health_score.toFixed(1)}</td>
                    <td className="td-mono">{(r.confidence * 100).toFixed(1)}%</td>
                    <td><StatusBadge value={r.severity} size="sm" /></td>
                    <td>
                      <StatusBadge
                        value={r.prediction === 1 ? 'anomaly' : 'normal'}
                        size="sm"
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="pagination">
            <button
              className="btn btn-secondary btn-sm"
              disabled={page === 0}
              onClick={() => setPage((p) => p - 1)}
              id="telemetry-prev-btn"
            >
              ← Prev
            </button>
            <span className="pagination-info">
              Page {page + 1} of {totalPages} ({records.length} records)
            </span>
            <button
              className="btn btn-secondary btn-sm"
              disabled={page >= totalPages - 1}
              onClick={() => setPage((p) => p + 1)}
              id="telemetry-next-btn"
            >
              Next →
            </button>
          </div>
        </div>
      )}
    </section>
  );
};
