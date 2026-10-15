import React from 'react';
import { ListOrdered, AlertTriangle, ArrowRight } from 'lucide-react';
import { FixPriorityItem } from '../types';

interface FixPriorityPageProps {
  items: FixPriorityItem[];
  onViewEvidence: (title: string, category: string, evidence: any) => void;
}

export const FixPriorityPage: React.FC<FixPriorityPageProps> = ({
  items,
  onViewEvidence
}) => {
  if (!items || items.length === 0) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
        No fix priority items available. Please analyze a repository.
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Feature 6: Multi-Signal Remediation Engine
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Multi-Signal Fix-Priority Engine
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Ranks source components using defect probability, technical debt density, change frequency, dependency blast radius, and estimated remediation effort.
        </p>
      </div>

      {/* Summary Counts */}
      <div className="card" style={{ display: 'flex', gap: '24px', flexWrap: 'wrap' }}>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>CRITICAL PRIORITIES</span>
          <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--risk-critical)' }}>
            {items.filter(i => i.priority === 'CRITICAL').length}
          </div>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>HIGH PRIORITIES</span>
          <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--risk-high)' }}>
            {items.filter(i => i.priority === 'HIGH').length}
          </div>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>AVERAGE RISK REDUCTION</span>
          <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--accent-sky)' }}>
            ~{Math.round(items.reduce((acc, i) => acc + (i.risk_reduction_potential ?? 0), 0) / Math.max(items.length, 1))} pts
          </div>
        </div>
      </div>

      {/* Prioritized List Cards */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {items.map((item) => (
          <div key={item.rank} className="card" style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '12px',
            borderLeft: item.priority === 'CRITICAL' ? '4px solid var(--risk-critical)' : '4px solid var(--accent-sky)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '10px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{
                  fontSize: '14px',
                  fontWeight: 700,
                  color: 'var(--text-secondary)',
                  background: '#0d131f',
                  padding: '4px 8px',
                  borderRadius: '4px',
                  border: '1px solid var(--border-color)'
                }}>
                  #{item.rank}
                </span>
                <code style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc' }}>
                  {item.target_path}
                </code>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                {item.remediation_effort && (
                  <span className="risk-badge" style={{ background: '#1e293b', color: 'var(--text-secondary)', border: '1px solid var(--border-color)' }}>
                    Effort: {item.remediation_effort}
                  </span>
                )}
                {item.risk_reduction_potential !== undefined && (
                  <span className="risk-badge" style={{ background: 'rgba(16, 185, 129, 0.1)', color: 'var(--risk-low)', border: '1px solid rgba(16, 185, 129, 0.3)' }}>
                    +{item.risk_reduction_potential} pts ({item.risk_reduction_pct ?? Math.round((item.risk_reduction_potential / Math.max(item.risk_score, 1)) * 100)}% reduction)
                  </span>
                )}
                {item.post_remediation_score !== undefined && (
                  <span className="risk-badge" style={{ background: '#1e293b', color: 'var(--accent-sky)', border: '1px solid var(--border-color)' }}>
                    Target: {item.post_remediation_score}/100
                  </span>
                )}
                <span className={`risk-badge ${item.priority}`}>
                  Current: {item.risk_score}/100
                </span>
              </div>
            </div>

            {/* Ranking Rationale (P0.6 Fix) */}
            {item.ranking_rationale && (
              <div style={{ fontSize: '12px', color: 'var(--accent-sky)' }}>
                <strong>Ranking Rationale:</strong> {item.ranking_rationale}
              </div>
            )}

            {/* Recommended Developer Investigation */}
            <div style={{
              padding: '12px 14px',
              backgroundColor: '#0d131f',
              borderRadius: '6px',
              border: '1px solid var(--border-color)',
              fontSize: '13px',
              color: 'var(--text-primary)',
              lineHeight: 1.5
            }}>
              <strong style={{ color: '#f8fafc', marginRight: '6px' }}>
                Recommended Investigation:
              </strong>
              {item.recommended_investigation}
            </div>

            {/* Contributing Signals Bar */}
            <div style={{ display: 'flex', gap: '14px', flexWrap: 'wrap', fontSize: '12px', color: 'var(--text-secondary)' }}>
              <span>Defects: <strong>{item.contributing_signals.defect_risk}</strong></span>
              <span>Tech Debt: <strong>{item.contributing_signals.technical_debt}</strong></span>
              <span>Churn: <strong>{item.contributing_signals.change_frequency}</strong></span>
              <span>Dependency Blast: <strong>{item.contributing_signals.dependency_impact}</strong></span>
              <span>Test Gap: <strong>{item.contributing_signals.protection_and_ownership_gaps}</strong></span>
            </div>

            {/* Footer with Evidence trigger */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: '8px', borderTop: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                Target Subsystem: <code>{item.affected_components.join(', ')}</code>
              </span>
              <button
                onClick={() => onViewEvidence(
                  `Priority #${item.rank}: ${item.target_path}`,
                  'Remediation Evidence Signals',
                  { metrics: item.evidence, contributing_signals: item.contributing_signals, ranking_rationale: item.ranking_rationale }
                )}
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
