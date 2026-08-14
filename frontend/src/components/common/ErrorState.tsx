/**
 * ErrorState — error card shown when an API call fails.
 */

import React from 'react';

interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = 'Failed to load data',
  message = 'An error occurred while fetching data from the backend.',
  onRetry,
}) => (
  <div className="error-state">
    <div className="error-state-icon">⚠️</div>
    <h3 className="error-state-title">{title}</h3>
    <p className="error-state-message">{message}</p>
    {onRetry && (
      <button className="btn btn-secondary" onClick={onRetry}>
        Retry
      </button>
    )}
  </div>
);
