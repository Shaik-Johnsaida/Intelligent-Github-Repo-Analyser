import React from 'react';
import { AlertTriangle, Inbox, RefreshCw } from 'lucide-react';

interface PageSkeletonProps {
  cards?: number;
}

export const PageSkeleton: React.FC<PageSkeletonProps> = ({ cards = 3 }) => {
  return (
    <div className="page-stack" aria-busy="true" aria-label="Loading repository analysis">
      <div className="flex-col-sm">
        <div className="skeleton skeleton-line" style={{ width: '180px' }} />
        <div className="skeleton skeleton-title" />
        <div className="skeleton skeleton-line" style={{ width: '65%' }} />
      </div>
      <div className="grid-auto-md">
        {Array.from({ length: cards }).map((_, idx) => (
          <div key={idx} className="card flex-col-sm">
            <div className="skeleton skeleton-line" style={{ width: '50%' }} />
            <div className="skeleton skeleton-box" />
          </div>
        ))}
      </div>
    </div>
  );
};

interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  actionLabel,
  onAction,
}) => {
  return (
    <div className="card state-card" role="status">
      <Inbox size={32} color="var(--color-text-muted)" aria-hidden="true" />
      <h2 style={{ fontSize: 'var(--text-xl)', fontWeight: 600, color: 'var(--color-text-primary)' }}>
        {title}
      </h2>
      <p style={{ fontSize: 'var(--text-base)', color: 'var(--color-text-secondary)', maxWidth: '520px' }}>
        {description}
      </p>
      {actionLabel && onAction && (
        <button type="button" onClick={onAction} className="btn btn-primary">
          {actionLabel}
        </button>
      )}
    </div>
  );
};

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = 'Unable to load analysis data',
  message,
  onRetry,
}) => {
  return (
    <div className="card card-danger-left state-card" role="alert">
      <AlertTriangle size={32} color="var(--color-risk-high)" aria-hidden="true" />
      <h2 style={{ fontSize: 'var(--text-xl)', fontWeight: 600, color: 'var(--color-text-primary)' }}>
        {title}
      </h2>
      <p style={{ fontSize: 'var(--text-base)', color: 'var(--color-text-secondary)', maxWidth: '520px' }}>
        {message}
      </p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="btn btn-secondary">
          <RefreshCw size={14} aria-hidden="true" />
          <span>Retry</span>
        </button>
      )}
    </div>
  );
};
