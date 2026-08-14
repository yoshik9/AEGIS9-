/**
 * TopBar — dashboard header with live clock and backend connection status.
 */

import React, { useEffect, useState } from 'react';
import { useHealth } from '../../hooks/useHealth';
import { StatusBadge } from '../common/StatusBadge';

export const TopBar: React.FC = () => {
  const { data: health, isLoading, isError } = useHealth();
  const [now, setNow] = useState(new Date());

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const timeStr = now.toLocaleTimeString('en-US', { hour12: false });
  const dateStr = now.toLocaleDateString('en-US', {
    weekday: 'short', month: 'short', day: 'numeric', year: 'numeric',
  });

  const connectionStatus = isError
    ? 'disconnected'
    : isLoading
      ? 'connecting'
      : health?.status === 'ok'
        ? 'online'
        : 'degraded';

  return (
    <header className="topbar" role="banner">
      <div className="topbar-left">
        <h1 className="topbar-page-title" id="page-title">
          AEGIS Dashboard
          <span className="topbar-mission-label">MSL / SMAP Telemetry System</span>
        </h1>
      </div>

      <div className="topbar-right">
        {/* Live clock */}
        <div className="topbar-clock">
          <span className="topbar-time">{timeStr} UTC</span>
          <span className="topbar-date">{dateStr}</span>
        </div>

        {/* Backend connection */}
        <div className="topbar-connection">
          <span className="topbar-connection-label">Backend:</span>
          <span className={`topbar-connection-dot topbar-connection-dot--${connectionStatus}`} />
          <StatusBadge
            value={isError ? 'down' : health?.status ?? 'loading'}
            size="sm"
          />
        </div>

        {/* Environment */}
        {health?.environment && (
          <div className="topbar-env">
            <span className="topbar-env-label">{health.environment.toUpperCase()}</span>
          </div>
        )}
      </div>
    </header>
  );
};
