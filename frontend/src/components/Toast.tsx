import React from 'react';
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react';

export interface ToastMessage {
  id: string;
  type: 'success' | 'error' | 'info';
  text: string;
}

interface ToastContainerProps {
  toasts: ToastMessage[];
  onDismiss: (id: string) => void;
}

export const ToastContainer: React.FC<ToastContainerProps> = ({ toasts, onDismiss }) => {
  if (toasts.length === 0) return null;

  return (
    <div className="toast-container" aria-live="polite" aria-atomic="true">
      {toasts.map((t) => (
        <div key={t.id} className={`toast toast-${t.type}`} role="status">
          {t.type === 'success' && <CheckCircle2 size={16} color="var(--color-risk-low)" aria-hidden="true" />}
          {t.type === 'error' && <AlertCircle size={16} color="var(--color-risk-critical)" aria-hidden="true" />}
          {t.type === 'info' && <Info size={16} color="var(--color-accent-sky)" aria-hidden="true" />}
          <div style={{ flex: 1 }}>{t.text}</div>
          <button
            type="button"
            onClick={() => onDismiss(t.id)}
            className="toast-dismiss"
            aria-label="Dismiss notification"
          >
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      ))}
    </div>
  );
};
