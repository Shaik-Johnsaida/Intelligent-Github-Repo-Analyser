import React from 'react';
import { Users, AlertTriangle, ShieldCheck, PieChart, Info } from 'lucide-react';
import { OwnershipResponse } from '../types';

interface OwnershipRiskPageProps {
  ownershipData: OwnershipResponse | null;
  onViewEvidence: (title: string, category: string, evidence: any) => void;
}

export const OwnershipRiskPage: React.FC<OwnershipRiskPageProps> = ({
  ownershipData,
  onViewEvidence
}) => {
  if (!ownershipData) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
        No contributor ownership risk data available for this repository.
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Feature 4: Socio-Technical Repository Dynamics
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Developer Knowledge Concentration / Ownership Risk
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Evaluates knowledge distribution across critical modules by combining developer modification shares, module criticality, and change frequency.
        </p>
      </div>

      {/* Concentration Score Header */}
      <div className="card" style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: '16px',
        borderLeft: '4px solid var(--accent-sky)'
      }}>
        <div>
          <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
            OVERALL KNOWLEDGE CONCENTRATION INDEX
          </span>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', marginTop: '4px' }}>
            <span style={{ fontSize: '32px', fontWeight: 700, color: '#f8fafc' }}>
              {ownershipData.overall_concentration_score}<span style={{ fontSize: '18px', color: 'var(--text-muted)' }}>/100</span>
            </span>
            <span className={`risk-badge ${ownershipData.concentration_level}`}>
              {ownershipData.concentration_level} CONCENTRATION RISK
            </span>
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '6px' }}>
            Evaluates repository knowledge redundancy and single-author bottlenecks (not developer performance).
          </div>
        </div>
      </div>

      {/* Module Ownership Analysis Table */}
      <div className="card">
        <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginBottom: '14px' }}>
          Module Criticality &amp; Knowledge Concentration Breakdown
        </h3>
        <div className="table-responsive">
          <table>
            <thead>
              <tr>
                <th>Module / Subsystem</th>
                <th>Criticality</th>
                <th>Top Contributor</th>
                <th>Share</th>
                <th>Concentration Risk</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {ownershipData.modules.map((mod, idx) => (
                <tr key={idx}>
                  <td><code>{mod.module_path}</code></td>
                  <td>
                    <span className={`risk-badge ${mod.criticality}`}>
                      {mod.criticality}
                    </span>
                  </td>
                  <td>{mod.top_contributor}</td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <div style={{ flex: 1, minWidth: '60px', height: '6px', background: '#1e293b', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{ width: `${mod.top_contributor_share}%`, height: '100%', background: mod.top_contributor_share > 70 ? 'var(--risk-high)' : 'var(--accent-sky)' }} />
                      </div>
                      <span style={{ fontSize: '12px', fontWeight: 600 }}>{mod.top_contributor_share}%</span>
                    </div>
                  </td>
                  <td>
                    <span className={`risk-badge ${mod.knowledge_concentration_risk}`}>
                      {mod.knowledge_concentration_risk}
                    </span>
                  </td>
                  <td>
                    <button
                      onClick={() => onViewEvidence(
                        `Module Ownership: ${mod.module_path}`,
                        'Contributor Distribution & Evidence',
                        { criticality: mod.criticality, contributors: mod.contributors, evidence: mod.evidence }
                      )}
                      className="btn btn-secondary"
                      style={{ padding: '3px 8px', fontSize: '11px' }}
                    >
                      View Evidence
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Contributor Distribution Summary */}
      <div className="card">
        <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginBottom: '14px' }}>
          Contributor Activity Distribution ({ownershipData.contributors_summary.length} contributors)
        </h3>
        <div className="table-responsive">
          <table>
            <thead>
              <tr>
                <th>Contributor</th>
                <th>Commits</th>
                <th>Commit Ratio</th>
                <th>Lines Added</th>
                <th>Lines Deleted</th>
              </tr>
            </thead>
            <tbody>
              {ownershipData.contributors_summary.map((c, idx) => (
                <tr key={idx}>
                  <td style={{ fontWeight: 600 }}>{c.name}</td>
                  <td>{c.commit_count}</td>
                  <td>{c.commit_percentage}%</td>
                  <td style={{ color: 'var(--risk-low)' }}>+{c.lines_added}</td>
                  <td style={{ color: 'var(--risk-high)' }}>-{c.lines_deleted}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
