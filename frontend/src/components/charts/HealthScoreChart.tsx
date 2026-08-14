/**
 * HealthScoreChart — line chart showing health score over prediction history.
 */

import React from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { PredictionHistoryRecord } from '../../types/reports';

interface HealthScoreChartProps {
  records: PredictionHistoryRecord[];
  maxPoints?: number;
}

export const HealthScoreChart: React.FC<HealthScoreChartProps> = ({
  records,
  maxPoints = 100,
}) => {
  // Sample evenly if there are too many records
  const step = Math.max(1, Math.floor(records.length / maxPoints));
  const chartData = records
    .filter((_, i) => i % step === 0)
    .map((r, i) => ({
      idx: i + 1,
      healthScore: Number(r.health_score.toFixed(1)),
      anomalyScore: Number((r.anomaly_score * 100).toFixed(1)),
      label: `#${r.record_index}`,
    }));

  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
        <XAxis
          dataKey="idx"
          tick={{ fill: '#64748b', fontSize: 11 }}
          tickLine={false}
          label={{ value: 'Sample Index', position: 'insideBottom', offset: -2, fill: '#64748b', fontSize: 11 }}
        />
        <YAxis
          domain={[0, 100]}
          tick={{ fill: '#64748b', fontSize: 11 }}
          tickLine={false}
          width={36}
        />
        <Tooltip
          contentStyle={{ background: '#1e293b', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 8 }}
          labelStyle={{ color: '#94a3b8', fontSize: 11 }}
          itemStyle={{ color: '#e2e8f0', fontSize: 12 }}
        />
        <ReferenceLine y={70} stroke="rgba(245,158,11,0.4)" strokeDasharray="4 4" label={{ value: 'Degraded', fill: '#f59e0b', fontSize: 10 }} />
        <ReferenceLine y={50} stroke="rgba(239,68,68,0.4)" strokeDasharray="4 4" label={{ value: 'Critical', fill: '#ef4444', fontSize: 10 }} />
        <Line
          type="monotone"
          dataKey="healthScore"
          stroke="#6366f1"
          strokeWidth={2}
          dot={false}
          name="Health Score"
        />
      </LineChart>
    </ResponsiveContainer>
  );
};
