import React from 'react';
import { FileCheck, AlertCircle, FileX2, CheckCircle2 } from 'lucide-react';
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

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Feature 7: Cross-Artifact Verification
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Repository Contract Consistency Engine
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Validates consistency across source code implementations, README documentation, OpenAPI definitions, configuration manifests, and CI/CD pipelines.
        </p>
      </div>

      {/* Stats Header */}
      <div className="card" style={{ display: 'flex', gap: '24px', flexWrap: 'wrap' }}>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>TOTAL INCONSISTENCIES</span>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc' }}>
            {contractData.total_findings}
          </div>
        </div>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>HIGH SEVERITY MISMATCHES</span>
          <div style={{ fontSize: '24px', fontWeight: 700, color: contractData.high_severity_count > 0 ? 'var(--risk-critical)' : 'var(--risk-low)' }}>
            {contractData.high_severity_count}
          </div>
        </div>
      </div>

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
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Contradiction between:</span>
                <code style={{ fontSize: '12px', padding: '2px 6px', background: '#0d131f', borderRadius: '4px', border: '1px solid var(--border-color)' }}>
                  {f.artifact_a}
                </code>
                <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>&harr;</span>
                <code style={{ fontSize: '12px', padding: '2px 6px', background: '#0d131f', borderRadius: '4px', border: '1px solid var(--border-color)' }}>
                  {f.artifact_b}
                </code>
              </div>
            </div>

            {/* Conflict Statement */}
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

            {/* Footer */}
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
              No Contract Inconsistencies Detected
            </div>
            <div style={{ fontSize: '13px', color: 'var(--text-muted)', marginTop: '4px' }}>
              Verified synchronization between source routes, README declarations, OpenAPI definitions, and CI/CD scripts.
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
