import React from 'react';
import { Fingerprint, Calculator, HelpCircle } from 'lucide-react';
import { RiskFingerprint, RiskDimension } from '../types';

interface RiskFingerprintPageProps {
  fingerprint: RiskFingerprint | null;
  onViewEvidence: (title: string, category: string, evidence: any) => void;
}

export const RiskFingerprintPage: React.FC<RiskFingerprintPageProps> = ({
  fingerprint,
  onViewEvidence
}) => {
  if (!fingerprint) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
        No risk fingerprint data available. Please select or analyze a repository first.
      </div>
    );
  }

  const dimensionsList: RiskDimension[] = Object.values(fingerprint.dimensions);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Feature 2: Multidimensional Risk Profiling
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Repository Risk Fingerprint
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Calibrated multi-signal profile combining structural density, defect ratios, technical debt, test coverage, volatility, dependencies, and socio-technical dynamics.
        </p>
      </div>

      {/* Overall Score Header */}
      <div className="card" style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: '16px',
        borderLeft: '4px solid var(--accent-sky)'
      }}>
        <div>
          <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
            SYNTHESIZED OVERALL REPOSITORY RISK (WEIGHTED MULTI-SIGNAL FUSION)
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', marginTop: '4px' }}>
            <span style={{ fontSize: '32px', fontWeight: 700, color: '#f8fafc' }}>
              {fingerprint.overall_score}<span style={{ fontSize: '18px', color: 'var(--text-muted)' }}>/100</span>
            </span>
            <span className={`risk-badge ${fingerprint.overall_level}`}>
              {fingerprint.overall_level}
            </span>
            <span className={`risk-badge ${fingerprint.confidence}`}>
              CONFIDENCE: {fingerprint.confidence}
            </span>
          </div>
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '6px' }}>
            {fingerprint.summary}
          </p>
        </div>
      </div>

      {/* 7 Dimensions Grid with Documented Formulas */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '18px' }}>
        {dimensionsList.map((dim) => (
          <div key={dim.name} className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '14px' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc' }}>
                  {dim.name}
                </h3>
                <span className={`risk-badge ${dim.level}`}>
                  {dim.level} ({dim.score}/100)
                </span>
              </div>

              {/* Normalization Formula */}
              {dim.metrics?.formula && (
                <div style={{
                  marginTop: '8px',
                  padding: '6px 10px',
                  background: '#0d131f',
                  border: '1px solid var(--border-color)',
                  borderRadius: '4px',
                  fontSize: '11px',
                  color: 'var(--accent-sky)',
                  fontFamily: 'monospace'
                }}>
                  Formula: {dim.metrics.formula}
                </div>
              )}

              {/* Evidence Points */}
              <div style={{ marginTop: '12px' }}>
                <span style={{ fontSize: '11px', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600 }}>
                  Primary Evidence
                </span>
                <ul style={{ paddingLeft: '16px', fontSize: '12px', color: 'var(--text-primary)', marginTop: '4px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  {dim.evidence.map((ev, i) => (
                    <li key={i}>{ev}</li>
                  ))}
                </ul>
              </div>

              {/* Responsible Source Components */}
              {dim.responsible_components && dim.responsible_components.length > 0 && (
                <div style={{ marginTop: '10px' }}>
                  <span style={{ fontSize: '11px', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600 }}>
                    Responsible Source Components
                  </span>
                  <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '4px' }}>
                    {dim.responsible_components.slice(0, 3).map((comp, idx) => (
                      <code key={idx} style={{ fontSize: '11px', padding: '2px 6px', background: '#0d131f', borderRadius: '4px', border: '1px solid var(--border-color)' }}>
                        {comp}
                      </code>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                {dim.contributing_factors.join(', ')}
              </span>
              <button
                onClick={() => onViewEvidence(`Risk Dimension: ${dim.name}`, 'Calibrated Metrics & Evidence', dim.metrics)}
                className="btn btn-secondary"
                style={{ padding: '3px 8px', fontSize: '11px' }}
              >
                View Evidence
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
