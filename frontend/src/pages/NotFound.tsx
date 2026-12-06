import React from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, Home } from 'lucide-react';

export const NotFound: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="state-card" style={{ maxWidth: '600px', margin: '48px auto' }}>
      <div
        style={{
          background: 'rgba(244, 63, 94, 0.1)',
          border: '1px solid rgba(244, 63, 94, 0.3)',
          borderRadius: 'var(--radius-lg)',
          padding: '16px',
          color: 'var(--color-risk-high)',
        }}
      >
        <AlertCircle size={40} aria-hidden="true" />
      </div>
      <h1 className="page-title" style={{ fontSize: '32px' }}>
        404 - Page Not Found
      </h1>
      <p className="page-subtitle">
        The requested analysis view or route does not exist within the Intelligent GitHub Repository Analyzer.
      </p>
      <button type="button" onClick={() => navigate('/')} className="btn btn-primary" style={{ marginTop: '8px' }}>
        <Home size={16} aria-hidden="true" />
        <span>Return to Overview</span>
      </button>
    </div>
  );
};

export default NotFound;
