/**
 * Analytics — Section 6
 * Charts for:
 * - Health score over time
 * - Anomaly count over time (by mission)
 * - Severity distribution
 * - Prediction distribution (Normal vs Anomaly)
 * - Model performance summary
 */

import React from 'react';
import { useModelComparison } from '../../hooks/useModelComparison';
import { usePredictionHistory } from '../../hooks/usePredictionHistory';
import { AnomalyCountChart } from '../charts/AnomalyCountChart';
import { HealthScoreChart } from '../charts/HealthScoreChart';
import { ModelComparisonChart } from '../charts/ModelComparisonChart';
import { SeverityDistributionChart } from '../charts/SeverityDistributionChart';
import { ErrorState } from '../common/ErrorState';
import { LoadingSpinner } from '../common/LoadingSpinner';

export const Analytics: React.FC = () => {
  const { data: predData, isLoading: predLoading, isError: predError, refetch: refetchPred } = usePredictionHistory(500);
  const { data: modelData, isLoading: modelLoading, isError: modelError } = useModelComparison();

  const records = predData?.records ?? [];
  const rankings = modelData?.rankings ?? [];

  if (predLoading || modelLoading) return <LoadingSpinner label="Loading telemetry analytics..." />;
  if (predError || modelError) return (
    <ErrorState
      title="Failed to load analytics"
      message="Could not load telemetry prediction data or model metrics."
      onRetry={() => refetchPred()}
    />
  );

  // Compute severity distribution
  const severityCounts = { low: 0, medium: 0, high: 0, critical: 0 };
  records.forEach((r) => {
    if (r.severity && severityCounts[r.severity] !== undefined) {
      severityCounts[r.severity] += 1;
    }
  });

  const severityData = [
    { name: 'Low', value: severityCounts.low },
    { name: 'Medium', value: severityCounts.medium },
    { name: 'High', value: severityCounts.high },
    { name: 'Critical', value: severityCounts.critical },
  ];

  // Compute mission anomaly breakdown
  const mslNormal = records.filter((r) => r.mission === 'MSL' && r.prediction === 0).length;
  const mslAnomaly = records.filter((r) => r.mission === 'MSL' && r.prediction === 1).length;
  const smapNormal = records.filter((r) => r.mission === 'SMAP' && r.prediction === 0).length;
  const smapAnomaly = records.filter((r) => r.mission === 'SMAP' && r.prediction === 1).length;

  const missionData = [
    { mission: 'MSL', normal: mslNormal, anomaly: mslAnomaly },
    { mission: 'SMAP', normal: smapNormal, anomaly: smapAnomaly },
  ];

  // Prediction distribution
  const totalAnomalies = records.filter((r) => r.prediction === 1).length;
  const totalNormal = records.length - totalAnomalies;
  const predictionData = [
    { name: 'Normal', value: totalNormal },
    { name: 'Anomaly', value: totalAnomalies },
  ];

  return (
    <section className="page-section" aria-labelledby="analytics-heading">
      <div className="section-header">
        <h2 className="section-title" id="analytics-heading">Operational Analytics & Metrics</h2>
        <span className="section-meta-inline">Aggregated visualization across 500 telemetry snapshots</span>
      </div>

      <div className="analytics-grid">
        {/* Health Score Over Time */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Health Score Over Telemetry Sequences</h3>
          </div>
          <div className="card-body">
            <HealthScoreChart records={records} />
          </div>
        </div>

        {/* Anomaly Count by Mission */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Normal vs Anomaly Count (by Mission)</h3>
          </div>
          <div className="card-body">
            <AnomalyCountChart data={missionData} />
          </div>
        </div>

        {/* Severity Distribution */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Severity Breakdown</h3>
          </div>
          <div className="card-body">
            <SeverityDistributionChart data={severityData} />
          </div>
        </div>

        {/* Prediction Distribution */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Prediction Distribution</h3>
          </div>
          <div className="card-body">
            <SeverityDistributionChart data={predictionData} />
          </div>
        </div>
      </div>

      {/* Model Performance Comparison */}
      {rankings.length > 0 && (
        <div className="card mt-4">
          <div className="card-header">
            <h3 className="card-title">ML Model Performance Summary</h3>
            <span className="card-subtitle">Comparison across 6 evaluated models</span>
          </div>
          <div className="card-body">
            <ModelComparisonChart rankings={rankings} />
          </div>
        </div>
      )}
    </section>
  );
};
