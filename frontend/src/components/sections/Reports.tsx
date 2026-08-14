/**
 * Reports — Section 8
 * Provides access and download options for available backend-generated reports
 * and prediction history.
 */

import React from 'react';
import { fetchReportFiles } from '../../api/reports';
import { useQuery } from '@tanstack/react-query';
import { EmptyState } from '../common/EmptyState';
import { ErrorState } from '../common/ErrorState';
import { LoadingSpinner } from '../common/LoadingSpinner';

export const Reports: React.FC = () => {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['reportFiles'],
    queryFn: fetchReportFiles,
  });

  const files = data?.files ?? [];

  const handleDownload = (endpoint: string) => {
    const baseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';
    const fullUrl = `${baseUrl}${endpoint.replace('/api/v1', '')}`;
    
    // Trigger browser download / open in tab
    window.open(fullUrl, '_blank');
  };

  return (
    <section className="page-section" aria-labelledby="reports-heading">
      <div className="section-header">
        <h2 className="section-title" id="reports-heading">Reports & Data Exports</h2>
        <span className="section-meta-inline">Access backend-generated evaluation reports and raw telemetry prediction history</span>
      </div>

      {isLoading && <LoadingSpinner label="Checking available report files..." />}
      {isError && (
        <ErrorState
          title="Failed to load report manifest"
          message="Could not connect to backend report service."
          onRetry={() => refetch()}
        />
      )}

      {!isLoading && !isError && files.length === 0 && (
        <EmptyState title="No reports available" message="No generated report files found on the server." />
      )}

      {!isLoading && !isError && files.length > 0 && (
        <div className="reports-grid">
          {files.map((file) => (
            <div key={file.id} className="card report-card">
              <div className="card-header">
                <h3 className="card-title">{file.name}</h3>
                <span className={`status-pill ${file.available ? 'status-pill--ok' : 'status-pill--down'}`}>
                  {file.available ? 'Available' : 'Missing'}
                </span>
              </div>
              <div className="card-body">
                <p className="report-desc">{file.description}</p>
                <div className="report-meta">
                  <span className="report-size">
                    {(file.size_bytes / 1024).toFixed(1)} KB
                  </span>
                  <span className="report-path">{file.path.split('/').pop()}</span>
                </div>
                <div className="report-actions mt-4">
                  <button
                    className="btn btn-primary btn-block"
                    disabled={!file.available}
                    onClick={() => handleDownload(file.endpoint)}
                  >
                    Download JSON Report
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
};
