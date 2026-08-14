/**
 * OperationalIntelligence — Section 4
 * Displays backend-generated operational intelligence summaries:
 * System Status, Health Score, Predicted Fault, Severity, Affected Component,
 * Root Cause, Recommended Action, and Alert Status.
 */

import React, { useState } from 'react';
import { usePredictionHistory } from '../../hooks/usePredictionHistory';
import { EmptyState } from '../common/EmptyState';
import { ErrorState } from '../common/ErrorState';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { StatusBadge } from '../common/StatusBadge';

export const OperationalIntelligence: React.FC = () => {
  const [selectedIndex, setSelectedIndex] = useState(0);
  const { data, isLoading, isError, refetch } = usePredictionHistory(100);

  const records = data?.records ?? [];
  const selectedRecord = records[selectedIndex] ?? records[0];
  const summary = selectedRecord?.operational_summary;

  if (isLoading) return <LoadingSpinner label="Loading operational intelligence..." />;
  if (isError) return (
    <ErrorState
      title="Failed to load Operational Intelligence"
      message="Could not fetch operational intelligence summaries."
      onRetry={() => refetch()}
    />
  );

  if (!summary || records.length === 0) {
    return <EmptyState title="No intelligence data" message="No operational summaries available." />;
  }

  return (
    <section className="page-section" aria-labelledby="op-intel-heading">
      <div className="section-header">
        <h2 className="section-title" id="op-intel-heading">Operational Intelligence</h2>
        <span className="section-meta-inline">AI-driven fault diagnosis & root cause analysis</span>
      </div>

      <div className="intelligence-layout">
        {/* Record selector list */}
        <div className="card intel-selector-card">
          <div className="card-header">
            <h3 className="card-title">Telemetry Events</h3>
            <span className="card-subtitle">{records.length} recent runs</span>
          </div>
          <div className="card-body p-0 intel-selector-list">
            {records.map((r, i) => (
              <button
                key={r.telemetry_id}
                className={`intel-selector-item ${i === selectedIndex ? 'intel-selector-item--active' : ''}`}
                onClick={() => setSelectedIndex(i)}
              >
                <div className="intel-selector-item-header">
                  <span className="intel-selector-id">{r.telemetry_id}</span>
                  <StatusBadge value={r.severity} size="sm" />
                </div>
                <div className="intel-selector-item-body">
                  <span className={`mission-badge mission-badge--${r.mission.toLowerCase()}`}>
                    {r.mission}
                  </span>
                  <span className="intel-selector-time">
                    {new Date(r.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Operational Intelligence Details Card */}
        <div className="intel-detail-container">
          <div className="card mb-4">
            <div className="card-header">
              <h3 className="card-title">Operational Summary — {summary.telemetry_id}</h3>
              <StatusBadge value={summary.system_status} />
            </div>
            <div className="card-body">
              <div className="intel-grid">
                <div className="intel-box">
                  <span className="intel-label">System Status</span>
                  <span className="intel-value font-bold">{summary.system_status}</span>
                </div>
                <div className="intel-box">
                  <span className="intel-label">Health Score</span>
                  <span className="intel-value font-bold">{summary.health_score.toFixed(1)} / 100</span>
                </div>
                <div className="intel-box">
                  <span className="intel-label">Severity Level</span>
                  <StatusBadge value={summary.severity_level.toLowerCase()} size="sm" />
                </div>
                <div className="intel-box">
                  <span className="intel-label">Alert Status</span>
                  <StatusBadge value={summary.alert_status} size="sm" />
                </div>
              </div>

              <hr className="divider" />

              <div className="intel-details-list">
                <div className="intel-detail-row">
                  <span className="intel-detail-label">Predicted Fault</span>
                  <span className="intel-detail-value highlight">{summary.predicted_fault}</span>
                </div>
                <div className="intel-detail-row">
                  <span className="intel-detail-label">Affected Component</span>
                  <span className="intel-detail-value">{summary.affected_component}</span>
                </div>
                <div className="intel-detail-row">
                  <span className="intel-detail-label">Root Cause Analysis</span>
                  <span className="intel-detail-value">{summary.root_cause}</span>
                </div>
                <div className="intel-detail-row">
                  <span className="intel-detail-label">Recommended Action</span>
                  <div className="intel-action-box">
                    <span className="intel-action-text">{summary.recommended_action}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Remediation recommendations */}
          {selectedRecord.recommendation && selectedRecord.recommendation.length > 0 && (
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Rule-Based Recommendations</h3>
              </div>
              <div className="card-body">
                <div className="recommendations-list">
                  {selectedRecord.recommendation.map((rec, idx) => (
                    <div key={idx} className="recommendation-card">
                      <div className="recommendation-header">
                        <span className="recommendation-action">{rec.action}</span>
                        <StatusBadge value={rec.priority.toLowerCase()} size="sm" />
                      </div>
                      <p className="recommendation-desc">{rec.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
};
