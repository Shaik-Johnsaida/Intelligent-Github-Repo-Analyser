import React from 'react';
import { EvidenceData, RiskDimension, RiskFingerprint } from '../types';
import { RiskBadge } from '../components/RiskBadge';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';
import { TermPopover } from '../components/TermPopover';

interface RiskFingerprintPageProps {
  fingerprint: RiskFingerprint | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
  onViewEvidence: (title: string, category: string, evidence: EvidenceData) => void;
}

export const RiskFingerprintPage: React.FC<RiskFingerprintPageProps> = ({
  fingerprint,
  isLoading,
  error,
  onRetry,
  onViewEvidence
}) => {
  if (isLoading) return <PageSkeleton cards={4} />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!fingerprint) {
    return (
      <EmptyState
        title="No risk fingerprint available"
        description="Analyze a completed repository to inspect its 7-dimension risk fingerprint."
      />
    );
  }

  const dimensionsList: RiskDimension[] = Object.values(fingerprint.dimensions);

  return (
    <div className="page-stack">
      <div>
        <div className="page-eyebrow">Feature 2: Multidimensional Risk Profiling</div>
        <div className="flex-row" style={{ gap: 'var(--space-3)' }}>
          <h1 className="page-title">Repository Risk Fingerprint</h1>
          <TermPopover
            term="Cyclomatic Complexity"
            explanation="Counts independent execution paths through a function (branches, loops, conditionals). Higher complexity makes code harder to test and review."
          />
        </div>
        <p className="page-subtitle">
          An overall health score and breakdown across 7 key areas: code complexity, bug fixes, test coverage, dependencies, comments, and team ownership.
        </p>
      </div>

      <div className="card card-accent-left flex-between">
        <div>
          <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--color-text-secondary)' }}>
            SYNTHESIZED OVERALL REPOSITORY RISK (WEIGHTED MULTI-SIGNAL FUSION)
          </div>
          <div className="flex-row" style={{ alignItems: 'baseline', gap: '10px', marginTop: '4px' }}>
            <span style={{ fontSize: '32px', fontWeight: 700, color: 'var(--color-text-primary)' }}>
              {fingerprint.overall_score}
              <span style={{ fontSize: '18px', color: 'var(--color-text-muted)' }}>/100</span>
            </span>
            <RiskBadge level={fingerprint.overall_level} />
            <RiskBadge level={fingerprint.confidence} label={`CONFIDENCE: ${fingerprint.confidence}`} />
          </div>
          <p style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-secondary)', marginTop: '6px' }}>
            {fingerprint.summary}
          </p>
        </div>
      </div>

      <div className="grid-auto-lg">
        {dimensionsList.map((dim) => (
          <article key={dim.name} className="card flex-col-md" style={{ justifyContent: 'space-between' }}>
            <div className="flex-col-sm">
              <div className="flex-between" style={{ alignItems: 'flex-start' }}>
                <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, color: 'var(--color-text-primary)' }}>
                  {dim.name}
                </h2>
                <RiskBadge level={dim.level} label={`${dim.level} (${dim.score}/100)`} />
              </div>

              {dim.metrics?.formula && (
                <div className="code-block" style={{ color: 'var(--color-accent-sky)', fontSize: 'var(--text-xs)' }}>
                  Formula: {String(dim.metrics.formula)}
                </div>
              )}

              <div>
                <div className="page-eyebrow" style={{ color: 'var(--color-text-muted)' }}>
                  Primary Evidence
                </div>
                <ul className="flex-col-sm" style={{ paddingLeft: '16px', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
                  {dim.evidence.map((ev, i) => (
                    <li key={i}>{ev}</li>
                  ))}
                </ul>
              </div>

              {dim.responsible_components && dim.responsible_components.length > 0 && (
                <div>
                  <div className="page-eyebrow" style={{ color: 'var(--color-text-muted)' }}>
                    Responsible Source Components
                  </div>
                  <div className="flex-row" style={{ marginTop: '4px' }}>
                    {dim.responsible_components.slice(0, 3).map((comp, idx) => (
                      <code key={idx} className="inline-code-pill">
                        {comp}
                      </code>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="flex-between" style={{ borderTop: '1px solid var(--color-border)', paddingTop: '10px' }}>
              <span style={{ fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
                {dim.contributing_factors.join(', ')}
              </span>
              <button
                type="button"
                onClick={() => onViewEvidence(`Risk Dimension: ${dim.name}`, 'Calibrated Metrics & Evidence', dim.metrics)}
                className="btn btn-secondary btn-xs"
              >
                View Evidence
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
};

export default RiskFingerprintPage;
