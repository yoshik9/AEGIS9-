/**
 * AppLayout — wrapper layout with Sidebar, TopBar, and main view container.
 */

import React from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from '../components/navigation/Sidebar';
import { TopBar } from '../components/navigation/TopBar';

export const AppLayout: React.FC = () => {
  return (
    <div className="app-layout">
      <Sidebar />
      <div className="app-main-wrapper">
        <TopBar />
        <main className="app-main-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
