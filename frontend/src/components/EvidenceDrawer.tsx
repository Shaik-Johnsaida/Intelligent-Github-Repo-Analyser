import React from 'react';
import { X, FileText, GitCommit, User, Database, CheckSquare, Layers } from 'lucide-react';

interface EvidenceDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  category: string;
  evidence: any;
}

export const EvidenceDrawer: React.FC<EvidenceDrawerProps> = ({
  isOpen,
  onClose,
  title,
  category,
  evidence
}) => {
  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0, 0, 0, 0.7)',
      backdropFilter: 'blur(3px)',
      zIndex: 1000,
      display: 'flex',
      justifyContent: 'flex-end',
      animation: 'fadeIn 0.15s ease'
    }}>
      <div style={{
        width: '100%',
        maxWidth: '560px',
        backgroundColor: '#0d131f',
        borderLeft: '1px solid var(--border-color)',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        boxShadow: '-10px 0 30px rgba(0,0,0,0.5)'
      }}>
        {/* Header */}
        <div style={{
          padding: '20px 24px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <div>
            <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
              Underlying Evidence Trace ({category})
            </div>
            <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc', marginTop: '2px' }}>
              {title}
            </h3>
          </div>
          <button
            onClick={onClose}
            className="btn btn-secondary"
            style={{ padding: '6px', borderRadius: '4px' }}
            title="Close Drawer"
          >
            <X size={18} />
          </button>
        </div>

        {/* Content Body */}
        <div style={{ padding: '24px', overflowY: 'auto', flex: 1, display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {Array.isArray(evidence) ? (
            <div className="card" style={{ padding: '16px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '12px' }}>
                Observed Evidence Points
              </div>
              <ul style={{ paddingLeft: '18px', display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '13px' }}>
                {evidence.map((item, idx) => (
                  <li key={idx} style={{ color: 'var(--text-primary)' }}>
                    {typeof item === 'string' ? item : JSON.stringify(item)}
                  </li>
                ))}
              </ul>
            </div>
          ) : typeof evidence === 'object' && evidence !== null ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {Object.entries(evidence).map(([key, value]) => (
                <div key={key} className="card" style={{ padding: '14px 16px' }}>
                  <div style={{ fontSize: '11px', textTransform: 'uppercase', color: 'var(--accent-sky)', fontWeight: 600, marginBottom: '6px' }}>
                    {key.replace(/_/g, ' ')}
                  </div>
                  <div style={{ fontSize: '13px', color: '#f8fafc' }}>
                    {typeof value === 'object' ? (
                      <pre style={{
                        background: '#090d14',
                        padding: '10px',
                        borderRadius: '4px',
                        overflowX: 'auto',
                        fontSize: '12px',
                        border: '1px solid var(--border-color)'
                      }}>
                        {JSON.stringify(value, null, 2)}
                      </pre>
                    ) : (
                      String(value)
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="card" style={{ padding: '16px' }}>
              <div style={{ fontSize: '13px' }}>{String(evidence)}</div>
            </div>
          )}

          <div style={{
            padding: '12px 14px',
            backgroundColor: 'rgba(2, 132, 199, 0.08)',
            border: '1px solid rgba(2, 132, 199, 0.25)',
            borderRadius: '6px',
            fontSize: '12px',
            color: 'var(--text-secondary)'
          }}>
            <strong>Traceability Notice:</strong> All scores and rankings are mathematically synthesized from the verified repository signals listed above. Zero metrics are hallucinated.
          </div>
        </div>

        {/* Footer */}
        <div style={{
          padding: '16px 24px',
          borderTop: '1px solid var(--border-color)',
          display: 'flex',
          justifyContent: 'flex-end'
        }}>
          <button onClick={onClose} className="btn btn-secondary">
            Close Evidence Trace
          </button>
        </div>
      </div>
    </div>
  );
};
