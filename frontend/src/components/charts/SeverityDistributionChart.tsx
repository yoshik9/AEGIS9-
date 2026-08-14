/**
 * SeverityDistributionChart — pie/donut chart for severity breakdown.
 */

import React from 'react';
import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';

interface SeverityDistributionChartProps {
  data: { name: string; value: number }[];
}

const SEVERITY_COLORS: Record<string, string> = {
  low:      '#10b981',
  medium:   '#f59e0b',
  high:     '#f97316',
  critical: '#ef4444',
};

export const SeverityDistributionChart: React.FC<SeverityDistributionChartProps> = ({ data }) => {
  const filteredData = data.filter((d) => d.value > 0);

  return (
    <ResponsiveContainer width="100%" height={220}>
      <PieChart>
        <Pie
          data={filteredData}
          cx="50%"
          cy="45%"
          innerRadius={60}
          outerRadius={90}
          paddingAngle={3}
          dataKey="value"
        >
          {filteredData.map((entry) => (
            <Cell
              key={entry.name}
              fill={SEVERITY_COLORS[entry.name.toLowerCase()] ?? '#6366f1'}
            />
          ))}
        </Pie>
        <Tooltip
          contentStyle={{ background: '#1e293b', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 8 }}
          itemStyle={{ color: '#e2e8f0', fontSize: 12 }}
        />
        <Legend
          iconType="circle"
          iconSize={8}
          formatter={(value) => (
            <span style={{ color: '#94a3b8', fontSize: 12, textTransform: 'capitalize' }}>{value}</span>
          )}
        />
      </PieChart>
    </ResponsiveContainer>
  );
};
