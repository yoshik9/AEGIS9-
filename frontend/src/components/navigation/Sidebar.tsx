/**
 * Sidebar — vertical navigation for the AEGIS telemetry dashboard.
 * Uses React Router NavLink for active state highlighting.
 */

import React from 'react';
import { NavLink } from 'react-router-dom';

interface NavItem {
  path: string;
  label: string;
  icon: string;
}

const NAV_ITEMS: NavItem[] = [
  { path: '/',             label: 'System Overview',    icon: '📊' },
  { path: '/telemetry',   label: 'Live Telemetry',     icon: '📡' },
  { path: '/anomalies',   label: 'Anomaly Monitor',    icon: '🔍' },
  { path: '/intelligence',label: 'Op. Intelligence',   icon: '🧠' },
  { path: '/alerts',      label: 'Alerts',             icon: '🚨' },
  { path: '/analytics',   label: 'Analytics',          icon: '📈' },
  { path: '/models',      label: 'Model Performance',  icon: '⚙️' },
  { path: '/reports',     label: 'Reports',            icon: '📄' },
];

export const Sidebar: React.FC = () => (
  <nav className="sidebar" role="navigation" aria-label="Main navigation">
    <div className="sidebar-brand">
      <span className="sidebar-logo">A</span>
      <div className="sidebar-brand-text">
        <span className="sidebar-title">AEGIS</span>
        <span className="sidebar-subtitle">Telemetry Engine</span>
      </div>
    </div>

    <ul className="sidebar-nav">
      {NAV_ITEMS.map(({ path, label, icon }) => (
        <li key={path} className="sidebar-nav-item">
          <NavLink
            to={path}
            end={path === '/'}
            className={({ isActive }) =>
              `sidebar-nav-link ${isActive ? 'sidebar-nav-link--active' : ''}`
            }
          >
            <span className="sidebar-nav-icon" aria-hidden="true">{icon}</span>
            <span className="sidebar-nav-label">{label}</span>
          </NavLink>
        </li>
      ))}
    </ul>

    <div className="sidebar-footer">
      <span className="sidebar-version">v0.1.0</span>
      <span className="sidebar-version">AEGIS-DEV</span>
    </div>
  </nav>
);
