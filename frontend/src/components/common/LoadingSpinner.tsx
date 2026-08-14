/**
 * LoadingSpinner — centered animated spinner for async loading states.
 */

import React from 'react';

interface LoadingSpinnerProps {
  label?: string;
  size?: 'sm' | 'md' | 'lg';
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  label = 'Loading…',
  size = 'md',
}) => (
  <div className={`loading-container loading-${size}`}>
    <div className="spinner" />
    {label && <p className="loading-label">{label}</p>}
  </div>
);
