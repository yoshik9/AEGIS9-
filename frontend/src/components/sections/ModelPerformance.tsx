/**
 * ModelPerformance — Section 7
 * Displays the existing evaluation results from reports/generated/model_comparison_summary.json:
 * Random Forest, XGBoost, Isolation Forest across MSL/SMAP missions.
 * Metrics: Accuracy, Precision, Recall, F1-score, ROC-AUC, Inference time, Composite score,
 * and highlights the selected best model.
 */

import React from 'react';
import { useBestModel, useModelComparison } from '../../hooks/useModelComparison';
import { ErrorState } from '../common/ErrorState';
import { LoadingSpinner } from '../common/LoadingSpinner';

export const ModelPerformance: React.FC = () => {
  const { data: comparison, isLoading: compLoading, isError: compError, refetch } = useModelComparison();
  const { data: bestModel, isLoading: bestLoading } = useBestModel();

  if (compLoading || bestLoading) return <LoadingSpinner label="Loading model benchmarks..." />;
  if (compError) return (
    <ErrorState
      title="Failed to load model comparison"
      message="Could not load evaluation report from backend."
      onRetry={() => refetch()}
    />
  );

  const rankings = comparison?.rankings ?? [];

  return (
    <section className="page-section" aria-labelledby="model-performance-heading">
      <div className="section-header">
        <h2 className="section-title" id="model-performance-heading">Machine Learning Model Performance</h2>
        <span className="section-meta-inline">AEGIS Pipeline Evaluation Summary ({rankings.length} models)</span>
      </div>

      {/* Best Model Banner */}
      {bestModel && (
        <div className="card best-model-banner mb-4">
          <div className="best-model-badge">SELECTED PRODUCTION MODEL</div>
          <div className="best-model-content">
            <div className="best-model-main">
              <h3 className="best-model-title">{bestModel.model_name} ({bestModel.mission} Mission)</h3>
              <p className="best-model-desc">
                Selected as active production model based on composite score across F1, ROC-AUC, and throughput.
              </p>
            </div>
            <div className="best-model-stats">
              <div className="best-stat">
                <span className="best-stat-label">Composite Score</span>
                <span className="best-stat-value">{(bestModel.composite_score * 100).toFixed(1)}%</span>
              </div>
              <div className="best-stat">
                <span className="best-stat-label">F1-Score</span>
                <span className="best-stat-value">{(bestModel.f1_score * 100).toFixed(1)}%</span>
              </div>
              <div className="best-stat">
                <span className="best-stat-label">ROC-AUC</span>
                <span className="best-stat-value">{(bestModel.roc_auc * 100).toFixed(1)}%</span>
              </div>
              <div className="best-stat">
                <span className="best-stat-label">Throughput</span>
                <span className="best-stat-value">{Math.round(bestModel.throughput_samples_per_sec).toLocaleString()} /s</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Evaluation Results Table */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Model Evaluation Matrix</h3>
          <span className="card-subtitle">All benchmarked models sorted by composite score rank</span>
        </div>
        <div className="card-body p-0">
          <div className="table-wrapper">
            <table className="data-table" aria-label="Model benchmark matrix">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Model</th>
                  <th>Mission</th>
                  <th>Accuracy</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1-Score</th>
                  <th>ROC-AUC</th>
                  <th>Inference Time</th>
                  <th>Composite Score</th>
                </tr>
              </thead>
              <tbody>
                {rankings.map((m) => {
                  const isBest = bestModel && m.model === bestModel.model_name && m.mission === bestModel.mission;
                  return (
                    <tr key={`${m.model}-${m.mission}`} className={isBest ? 'table-row-highlight' : ''}>
                      <td>
                        <span className={`rank-pill ${m.rank === 1 ? 'rank-pill--gold' : ''}`}>
                          #{m.rank}
                        </span>
                      </td>
                      <td>
                        <div className="font-bold">{m.model}</div>
                        {isBest && <span className="best-tag">Active Model</span>}
                      </td>
                      <td>
                        <span className={`mission-badge mission-badge--${m.mission.toLowerCase()}`}>
                          {m.mission}
                        </span>
                      </td>
                      <td className="td-mono">{(m.accuracy * 100).toFixed(1)}%</td>
                      <td className="td-mono">{(m.precision * 100).toFixed(1)}%</td>
                      <td className="td-mono">{(m.recall * 100).toFixed(1)}%</td>
                      <td className="td-mono">
                        <strong style={{ color: m.f1_score >= 0.7 ? '#10b981' : '#f59e0b' }}>
                          {(m.f1_score * 100).toFixed(1)}%
                        </strong>
                      </td>
                      <td className="td-mono">{(m.roc_auc * 100).toFixed(1)}%</td>
                      <td className="td-mono">{(m.inference_time_sec * 1000).toFixed(1)} ms</td>
                      <td>
                        <div className="composite-score-badge">
                          {(m.composite_score * 100).toFixed(1)}%
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
};
