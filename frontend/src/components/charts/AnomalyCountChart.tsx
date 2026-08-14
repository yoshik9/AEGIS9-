/**
 * AnomalyCountChart — bar chart of anomaly vs normal counts by mission.
 */

import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

interface MissionStats {
  mission: string;
  normal: number;
  anomaly: number;
}

interface AnomalyCountChartProps {
  data: MissionStats[];
}

export const AnomalyCountChart: React.FC<AnomalyCountChartProps> = ({ data }) => (
  <ResponsiveContainer width="100%" height={220}>
    <BarChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
      <XAxis dataKey="mission" tick={{ fill: '#64748b', fontSize: 12 }} tickLine={false} />
      <YAxis tick={{ fill: '#64748b', fontSize: 11 }} tickLine={false} width={42} />
      <Tooltip
        contentStyle={{ background: '#1e293b', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 8 }}
        itemStyle={{ color: '#e2e8f0', fontSize: 12 }}
      />
      <Legend
        formatter={(value) => (
          <span style={{ color: '#94a3b8', fontSize: 12 }}>{value}</span>
        )}
      />
      <Bar dataKey="normal" name="Normal" fill="#10b981" radius={[4, 4, 0, 0]} />
      <Bar dataKey="anomaly" name="Anomaly" fill="#ef4444" radius={[4, 4, 0, 0]} />
    </BarChart>
  </ResponsiveContainer>
);
