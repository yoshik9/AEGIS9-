import React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useHealth } from './hooks/useHealth.ts';

const queryClient = new QueryClient();

function DashboardContent() {
  const { data: health, isLoading, isError } = useHealth();

  return (
    <div className="dashboard-container">
      <header className="dashboard-header">
        <div className="brand">
          <h1>AEGIS</h1>
          <span className="subtitle">System Observability Platform</span>
        </div>
        <div className="status-badge-container">
          <span className="status-label">System Status:</span>
          {isLoading && <span className="status-indicator status-loading">Checking...</span>}
          {isError && <span className="status-indicator status-down">Disconnected</span>}
          {health && (
            <span className={`status-indicator status-${health.status}`}>
              {health.status.toUpperCase()}
            </span>
          )}
        </div>
      </header>
      
      <main className="dashboard-main">
        <section className="welcome-panel">
          <h2>Welcome to AEGIS</h2>
          <p>
            AI-driven Explainable General Intelligence for System Observability.
          </p>
          <div className="quick-info">
            <div className="info-card">
              <h3>Database</h3>
              <p className="value">
                {health?.components.find(c => c.name === 'database')?.status === 'ok' ? 'Connected' : 'Unavailable'}
              </p>
            </div>
            <div className="info-card">
              <h3>Environment</h3>
              <p className="value">{health?.environment || 'development'}</p>
            </div>
            <div className="info-card">
              <h3>Version</h3>
              <p className="value">{health?.version || '0.1.0'}</p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <DashboardContent />
    </QueryClientProvider>
  );
}
