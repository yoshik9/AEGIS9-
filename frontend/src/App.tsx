/**
 * AEGIS Frontend Main Application Entry
 * Configures React Router with routes for all 8 dashboard sections.
 */

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';

import { AppLayout } from './layouts/AppLayout';
import { AlertsPanel } from './components/sections/AlertsPanel';
import { Analytics } from './components/sections/Analytics';
import { AnomalyMonitoring } from './components/sections/AnomalyMonitoring';
import { LiveTelemetry } from './components/sections/LiveTelemetry';
import { ModelPerformance } from './components/sections/ModelPerformance';
import { OperationalIntelligence } from './components/sections/OperationalIntelligence';
import { Reports } from './components/sections/Reports';
import { SystemOverview } from './components/sections/SystemOverview';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<AppLayout />}>
            <Route index element={<SystemOverview />} />
            <Route path="telemetry" element={<LiveTelemetry />} />
            <Route path="anomalies" element={<AnomalyMonitoring />} />
            <Route path="intelligence" element={<OperationalIntelligence />} />
            <Route path="alerts" element={<AlertsPanel />} />
            <Route path="analytics" element={<Analytics />} />
            <Route path="models" element={<ModelPerformance />} />
            <Route path="reports" element={<Reports />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
