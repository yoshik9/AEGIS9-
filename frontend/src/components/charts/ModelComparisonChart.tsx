/**
 * ModelComparisonChart — grouped bar chart comparing key metrics across all models.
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
import type { ModelRanking } from '../../types/reports';

interface ModelComparisonChartProps {
  rankings: ModelRanking[];
}

export const ModelComparisonChart: React.FC<ModelComparisonChartProps> = ({ rankings }) => {
  const chartData = rankings.map((r) => ({
    name: `${r.model}\n(${r.mission})`,
    label: `${r.model} / ${r.mission}`,
    Accuracy: Number((r.accuracy * 100).toFixed(1)),
    'F1 Score': Number((r.f1_score * 100).toFixed(1)),
    'ROC-AUC': Number((r.roc_auc * 100).toFixed(1)),
    'Composite': Number((r.composite_score * 100).toFixed(1)),
  }));

  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 40 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
        <XAxis
          dataKey="label"
          tick={{ fill: '#64748b', fontSize: 10 }}
          tickLine={false}
          angle={-30}
          textAnchor="end"
          interval={0}
        />
        <YAxis
          domain={[0, 100]}
          tick={{ fill: '#64748b', fontSize: 11 }}
          tickLine={false}
          width={36}
          tickFormatter={(v) => `${v}%`}
        />
        <Tooltip
          contentStyle={{ background: '#1e293b', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 8 }}
          itemStyle={{ color: '#e2e8f0', fontSize: 12 }}
          formatter={(v: number) => `${v}%`}
        />
        <Legend
          wrapperStyle={{ paddingTop: 16 }}
          formatter={(value) => (
            <span style={{ color: '#94a3b8', fontSize: 12 }}>{value}</span>
          )}
        />
        <Bar dataKey="Accuracy"  fill="#6366f1" radius={[4, 4, 0, 0]} />
        <Bar dataKey="F1 Score"  fill="#a855f7" radius={[4, 4, 0, 0]} />
        <Bar dataKey="ROC-AUC"  fill="#06b6d4" radius={[4, 4, 0, 0]} />
        <Bar dataKey="Composite" fill="#10b981" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
};
