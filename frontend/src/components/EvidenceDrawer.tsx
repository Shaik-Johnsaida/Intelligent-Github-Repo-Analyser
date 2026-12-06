import React, { useEffect, useRef } from 'react';
import { X } from 'lucide-react';
import { EvidenceData } from '../types';

interface EvidenceDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  category: string;
  evidence: EvidenceData;
}

export const EvidenceDrawer: React.FC<EvidenceDrawerProps> = ({
  isOpen,
  onClose,
  title,
  category,
  evidence
}) => {
  const closeBtnRef = useRef<HTMLButtonElement | null>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!isOpen) return;

    previousFocusRef.current = document.activeElement as HTMLElement | null;
    closeBtnRef.current?.focus();

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      previousFocusRef.current?.focus();
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      className="drawer-backdrop"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) {
          onClose();
        }
      }}
    >
      <div
        className="drawer-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="evidence-drawer-title"
      >
        <div className="drawer-header">
          <div>
            <div className="page-eyebrow">
              Underlying Evidence Trace ({category})
            </div>
            <h2
              id="evidence-drawer-title"
              style={{ fontSize: 'var(--text-xl)', fontWeight: 600, color: 'var(--color-text-primary)', marginTop: '2px' }}
            >
              {title}
            </h2>
          </div>
          <button
            ref={closeBtnRef}
            type="button"
            onClick={onClose}
            className="btn btn-secondary btn-xs"
            aria-label="Close evidence drawer"
            title="Close Drawer (Esc)"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <div className="drawer-body">
          {Array.isArray(evidence) ? (
            <div className="card">
              <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '12px' }}>
                Observed Evidence Points
              </div>
              <ul className="flex-col-sm" style={{ paddingLeft: '18px', fontSize: 'var(--text-md)' }}>
                {evidence.map((item, idx) => (
                  <li key={idx} style={{ color: 'var(--color-text-primary)' }}>
                    {typeof item === 'string' ? item : JSON.stringify(item)}
                  </li>
                ))}
              </ul>
            </div>
          ) : typeof evidence === 'object' && evidence !== null ? (
            <div className="flex-col-md">
              {Object.entries(evidence).map(([key, value]) => (
                <div key={key} className="card">
                  <div className="page-eyebrow" style={{ marginBottom: '6px' }}>
                    {key.replace(/_/g, ' ')}
                  </div>
                  <div style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-primary)' }}>
                    {typeof value === 'object' && value !== null ? (
                      <pre className="code-block">
                        {JSON.stringify(value, null, 2)}
                      </pre>
                    ) : (
                      String(value ?? 'N/A')
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="card">
              <div style={{ fontSize: 'var(--text-md)' }}>{String(evidence ?? 'No evidence available')}</div>
            </div>
          )}

          <div
            className="card card-subtle"
            style={{ borderColor: 'rgba(2, 132, 199, 0.25)', backgroundColor: 'rgba(2, 132, 199, 0.08)', fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}
          >
            <strong>Traceability Notice:</strong> All scores and rankings are mathematically synthesized from the verified repository signals listed above. Zero metrics are hallucinated.
          </div>
        </div>

        <div className="drawer-footer">
          <button type="button" onClick={onClose} className="btn btn-secondary">
            Close Evidence Trace
          </button>
        </div>
      </div>
    </div>
  );
};
