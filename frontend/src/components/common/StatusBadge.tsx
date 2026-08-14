/**
 * StatusBadge — severity and status color-coded pill badge.
 */

import React from 'react';

type Variant = 'low' | 'medium' | 'high' | 'critical' | 'open' | 'acknowledged' | 'resolved' |
               'ok' | 'degraded' | 'down' | 'LOADED' | 'FALLBACK' | 'UNLOADED' | 'normal' | 'anomaly';

interface StatusBadgeProps {
  value: string;
  variant?: Variant;
  size?: 'sm' | 'md';
}

function resolveVariant(value: string): Variant {
  const v = value.toLowerCase();
  if (['low', 'medium', 'high', 'critical'].includes(v)) return v as Variant;
  if (['open', 'acknowledged', 'resolved'].includes(v)) return v as Variant;
  if (['ok', 'degraded', 'down'].includes(v)) return v as Variant;
  if (v === 'loaded') return 'LOADED';
  if (v === 'fallback') return 'FALLBACK';
  if (v === 'unloaded') return 'UNLOADED';
  if (v === 'normal') return 'normal';
  if (v === 'anomaly') return 'anomaly';
  return 'low';
}

const variantClasses: Record<string, string> = {
  low:          'badge-low',
  medium:       'badge-medium',
  high:         'badge-high',
  critical:     'badge-critical',
  open:         'badge-high',
  acknowledged: 'badge-medium',
  resolved:     'badge-ok',
  ok:           'badge-ok',
  degraded:     'badge-medium',
  down:         'badge-critical',
  LOADED:       'badge-ok',
  FALLBACK:     'badge-medium',
  UNLOADED:     'badge-critical',
  normal:       'badge-ok',
  anomaly:      'badge-critical',
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ value, variant, size = 'md' }) => {
  const resolved = variant ?? resolveVariant(value);
  const cls = variantClasses[resolved] ?? 'badge-low';
  return (
    <span className={`badge ${cls} ${size === 'sm' ? 'badge-sm' : ''}`}>
      {value.toUpperCase()}
    </span>
  );
};
