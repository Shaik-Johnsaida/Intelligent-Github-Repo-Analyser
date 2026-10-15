import React from 'react';
import { FileCheck, AlertCircle, CheckCircle2, ShieldCheck, AlertTriangle } from 'lucide-react';
import { ContractConsistencyResponse } from '../types';

interface ContractConsistencyPageProps {
  contractData: ContractConsistencyResponse | null;
  onViewEvidence: (title: string, category: string, evidence: any) => void;
}

export const ContractConsistencyPage: React.FC<ContractConsistencyPageProps> = ({
  contractData,
  onViewEvidence
}) => {
  if (!contractData) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
        No contract consistency findings available for this repository.
      </div>
    );
  }

  const cov = contractData.coverage;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Feature 7: Cross-Artifact Verification
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Repository Contract Consistency Engine &amp; Audit Coverage
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Validates synchronization across source code, README documentation, OpenAPI definitions, configuration manifests, and CI/CD pipelines.
        </p>
      </div>

      {/* Contract Audit Coverage Banner (P1.7 Fix) */}
      {cov && (
        <div className="card" style={{ borderLeft: '4px solid var(--accent-sky)', display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
            <div>
              <div style={{ fontSize: '11px', textTransform: 'uppercase', color: 'var(--accent-sky)', fontWeight: 600 }}>
                CONTRACT AUDIT COVERAGE
              </div>
              <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc' }}>
                {cov.assessment} COVERAGE ({cov.contracts_checked} Contracts Verified Across {cov.artifacts_examined_count} Artifacts)
              </div>
            </div>
            <div style={{ display: 'flex', gap: '8px' }}>
              <span className="risk-badge LOW">Passed: {cov.checks_passed}</span>
              <span className={`risk-badge ${cov.checks_failed > 0 ? 'HIGH' : 'LOW'}`}>Failed: {cov.checks_failed}</span>
            </div>
          </div>

          {/* Examined Artifacts List */}
          <div>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)', fontWeight: 600 }}>Artifacts Examined:</span>
            <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '4px' }}>
              {cov.artifacts_examined.map((art, idx) => (
                <code key={idx} style={{ fontSize: '11px', padding: '2px 6px', background: '#0d131f', borderRadius: '4px', border: '1px solid var(--border-color)' }}>
                  {art}
                </code>
              ))}
            </div>
          </div>

          {/* Skipped Checks */}
          {cov.skipped_checks && cov.skipped_checks.length > 0 && (
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              <strong>Skipped Checks:</strong> {cov.skipped_checks.join(' ')}
            </div>
          )}
        </div>
      )}

      {/* Findings List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {contractData.findings.map((f) => (
          <div
            key={f.id}
            className="card"
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
              borderLeft: f.severity === 'HIGH' ? '4px solid var(--risk-critical)' : '4px solid var(--risk-medium)'
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '10px' }}>
              <div>
                <span className={`risk-badge ${f.severity}`} style={{ marginBottom: '6px' }}>
                  {f.severity} SEVERITY
                </span>
                <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginTop: '4px' }}>
                  {f.finding_type}
                </h3>
              </div>
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Contradiction:</span>
                <code style={{ fontSize: '12px', padding: '2px 6px', background: '#0d131f', borderRadius: '4px', border: '1px solid var(--border-color)' }}>
                  {f.artifact_a}
                </code>
                <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>&harr;</span>
                <code style={{ fontSize: '12px', padding: '2px 6px', background: '#0d131f', borderRadius: '4px', border: '1px solid var(--border-color)' }}>
                  {f.artifact_b}
                </code>
              </div>
            </div>

            <div style={{
              padding: '12px 14px',
              backgroundColor: '#0d131f',
              borderRadius: '6px',
              border: '1px solid var(--border-color)',
              fontSize: '13px',
              color: 'var(--text-primary)',
              lineHeight: 1.5
            }}>
              {f.conflict}
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', paddingTop: '6px' }}>
              <button
                onClick={() => onViewEvidence(
                  `${f.finding_type}: ${f.artifact_a} vs ${f.artifact_b}`,
                  'Contract Conflict Evidence',
                  f.evidence
                )}
                className="btn btn-secondary"
                style={{ padding: '3px 8px', fontSize: '11px' }}
              >
                View Conflict Evidence
              </button>
            </div>
          </div>
        ))}

        {contractData.findings.length === 0 && (
          <div className="card" style={{ textAlign: 'center', padding: '36px', color: 'var(--text-secondary)' }}>
            <CheckCircle2 size={32} color="var(--risk-low)" style={{ margin: '0 auto 12px' }} />
            <div style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>
              Zero Contract Inconsistencies Detected
            </div>
            <div style={{ fontSize: '13px', color: 'var(--text-muted)', marginTop: '4px' }}>
              Verified synchronization across all {cov?.artifacts_examined_count ?? 0} audited artifacts ({cov?.checks_passed ?? 0} contracts verified).
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
