/**
 * MetricCard — KPI display card with title, value, subtitle, and optional trend.
 */

import React from 'react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: string;          // emoji or text icon
  trend?: 'up' | 'down' | 'neutral';
  trendLabel?: string;
  accentColor?: string;   // CSS color string (used for left border accent)
  loading?: boolean;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  trend,
  trendLabel,
  accentColor,
  loading = false,
}) => {
  const trendIcon = trend === 'up' ? '▲' : trend === 'down' ? '▼' : '─';
  const trendCls = trend === 'up' ? 'trend-up' : trend === 'down' ? 'trend-down' : 'trend-neutral';

  return (
    <div className="metric-card" style={accentColor ? { borderLeftColor: accentColor } : undefined}>
      {loading ? (
        <div className="metric-card-loading">
          <div className="skeleton skeleton-title" />
          <div className="skeleton skeleton-value" />
        </div>
      ) : (
        <>
          <div className="metric-card-header">
            {icon && <span className="metric-card-icon">{icon}</span>}
            <span className="metric-card-title">{title}</span>
          </div>
          <div className="metric-card-value">{value}</div>
          {(subtitle || trendLabel) && (
            <div className="metric-card-footer">
              {trendLabel && (
                <span className={`metric-trend ${trendCls}`}>
                  {trendIcon} {trendLabel}
                </span>
              )}
              {subtitle && <span className="metric-card-subtitle">{subtitle}</span>}
            </div>
          )}
        </>
      )}
    </div>
  );
};
