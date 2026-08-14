/**
 * EmptyState — placeholder shown when a list/table has no data.
 */

import React from 'react';

interface EmptyStateProps {
  icon?: string;
  title?: string;
  message?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon,
  title = 'No data available',
  message = 'There are no records to display at this time.',
}) => (
  <div className="empty-state">
    {icon && <div className="empty-state-icon">{icon}</div>}
    <h3 className="empty-state-title">{title}</h3>
    <p className="empty-state-message">{message}</p>
  </div>
);
