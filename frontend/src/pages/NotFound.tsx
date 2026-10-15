import React from 'react';
import { AlertCircle, Home } from 'lucide-react';

interface NotFoundProps {
  onGoHome: () => void;
}

export const NotFound: React.FC<NotFoundProps> = ({ onGoHome }) => {
  return (
    <div style={{
      maxWidth: '600px',
      margin: '60px auto',
      textAlign: 'center',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      gap: '16px'
    }}>
      <div style={{
        background: 'rgba(244, 63, 94, 0.1)',
        border: '1px solid rgba(244, 63, 94, 0.3)',
        borderRadius: '8px',
        padding: '16px',
        color: 'var(--risk-high)'
      }}>
        <AlertCircle size={40} />
      </div>
      <h1 style={{ fontSize: '32px', fontWeight: 700, color: '#f8fafc' }}>
        404 - Page Not Found
      </h1>
      <p style={{ fontSize: '15px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
        The requested analysis view or route does not exist within the Intelligent Repository Analyzer.
      </p>
      <button onClick={onGoHome} className="btn btn-primary" style={{ marginTop: '8px' }}>
        <Home size={16} />
        <span>Return to Overview</span>
      </button>
    </div>
  );
};
