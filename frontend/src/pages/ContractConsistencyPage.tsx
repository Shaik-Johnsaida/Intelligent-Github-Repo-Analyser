import React from 'react';
import { CheckCircle2 } from 'lucide-react';
import { ContractConsistencyResponse, EvidenceData } from '../types';
import { RiskBadge } from '../components/RiskBadge';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';

interface ContractConsistencyPageProps {
  contractData: ContractConsistencyResponse | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
  onViewEvidence: (title: string, category: string, evidence: EvidenceData) => void;
}

export const ContractConsistencyPage: React.FC<ContractConsistencyPageProps> = ({
  contractData,
  isLoading,
  error,
  onRetry,
  onViewEvidence
}) => {
  if (isLoading) return <PageSkeleton cards={2} />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!contractData) {
    return (
      <EmptyState
        title="No contract consistency findings available"
        description="Analyze a repository to compare its code routes, documentation, specs, and CI workflows."
      />
    );
  }

  const cov = contractData.coverage;

  return (
    <div className="page-stack">
      <div>
        <div className="page-eyebrow">Feature 7: Code, Docs &amp; Config Sync</div>
        <h1 className="page-title">Contract Consistency Checker</h1>
        <p className="page-subtitle">
          Checks that your code, README guides, API endpoints, and CI/CD pipelines all agree with each other.
        </p>
      </div>

      {cov && (
        <div className="card card-accent-left flex-col-md">
          <div className="flex-between">
            <div>
              <div className="page-eyebrow">CONTRACT AUDIT COVERAGE</div>
              <div style={{ fontSize: 'var(--text-xl)', fontWeight: 700, color: 'var(--color-text-primary)' }}>
                {cov.assessment} COVERAGE ({cov.contracts_checked} Contracts Verified Across {cov.artifacts_examined_count} Artifacts)
              </div>
            </div>
            <div className="flex-row">
              <RiskBadge level="LOW" label={`Passed: ${cov.checks_passed}`} />
              <RiskBadge level={cov.checks_failed > 0 ? 'HIGH' : 'LOW'} label={`Failed: ${cov.checks_failed}`} />
            </div>
          </div>

          <div>
            <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', fontWeight: 600 }}>
              Artifacts Examined:
            </span>
            <div className="flex-row" style={{ marginTop: '4px' }}>
              {cov.artifacts_examined.map((art, idx) => (
                <code key={idx} className="inline-code-pill">
                  {art}
                </code>
              ))}
            </div>
          </div>

          {cov.skipped_checks && cov.skipped_checks.length > 0 && (
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
              <strong>Skipped Checks:</strong> {cov.skipped_checks.join(' ')}
            </div>
          )}
        </div>
      )}

      <div className="flex-col-md">
        {contractData.findings.map((f) => (
          <article
            key={f.id}
            className={`card flex-col-sm ${f.severity === 'HIGH' ? 'card-danger-left' : 'card-warning-left'}`}
            style={{ gap: 'var(--space-3)' }}
          >
            <div className="flex-between" style={{ alignItems: 'flex-start' }}>
              <div>
                <RiskBadge level={f.severity} label={`${f.severity} SEVERITY`} />
                <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, color: 'var(--color-text-primary)', marginTop: '6px' }}>
                  {f.finding_type}
                </h2>
              </div>
              <div className="flex-row">
                <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>Contradiction:</span>
                <code className="inline-code-pill">{f.artifact_a}</code>
                <span style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>&harr;</span>
                <code className="inline-code-pill">{f.artifact_b}</code>
              </div>
            </div>

            <div className="card card-subtle" style={{ padding: '12px 14px', fontSize: 'var(--text-md)' }}>
              {f.conflict}
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="button"
                onClick={() =>
                  onViewEvidence(
                    `${f.finding_type}: ${f.artifact_a} vs ${f.artifact_b}`,
                    'Contract Conflict Evidence',
                    f.evidence
                  )
                }
                className="btn btn-secondary btn-xs"
              >
                View Conflict Evidence
              </button>
            </div>
          </article>
        ))}

        {contractData.findings.length === 0 && (
          <div className="card state-card">
            <CheckCircle2 size={32} color="var(--color-risk-low)" aria-hidden="true" />
            <div style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>
              Zero Contract Inconsistencies Detected
            </div>
            <div style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-muted)' }}>
              Verified synchronization across all {cov?.artifacts_examined_count ?? 0} audited artifacts ({cov?.checks_passed ?? 0} contracts verified).
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ContractConsistencyPage;
