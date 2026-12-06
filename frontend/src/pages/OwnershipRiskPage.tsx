import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from 'recharts';
import { EvidenceData, OwnershipResponse } from '../types';
import { RiskBadge } from '../components/RiskBadge';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';
import { TermPopover } from '../components/TermPopover';

interface OwnershipRiskPageProps {
  ownershipData: OwnershipResponse | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
  onViewEvidence: (title: string, category: string, evidence: EvidenceData) => void;
}

export const OwnershipRiskPage: React.FC<OwnershipRiskPageProps> = ({
  ownershipData,
  isLoading,
  error,
  onRetry,
  onViewEvidence
}) => {
  if (isLoading) return <PageSkeleton cards={3} />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!ownershipData) {
    return (
      <EmptyState
        title="No ownership risk data available"
        description="Analyze a repository to inspect contributor concentration and bus-factor bottlenecks."
      />
    );
  }

  const barData = ownershipData.contributors_summary.slice(0, 10).map((c) => ({
    name: c.name.length > 16 ? `${c.name.slice(0, 14)}..` : c.name,
    share: c.commit_percentage,
    commits: c.commit_count,
  }));

  return (
    <div className="page-stack">
      <div>
        <div className="page-eyebrow">Feature 4: Team Knowledge &amp; Ownership</div>
        <div className="flex-row" style={{ gap: 'var(--space-3)' }}>
          <h1 className="page-title">Developer Knowledge &amp; Single-Author Bottlenecks</h1>
          <TermPopover
            term="HHI"
            explanation="Herfindahl-Hirschman Index (HHI) sums the squared commit shares across contributors (0–100). Higher scores mean one person owns most changes."
          />
          <TermPopover
            term="Bus Factor"
            explanation="Bus factor measures knowledge risk: if a critical module relies heavily on a single contributor, losing that person slows maintenance."
          />
        </div>
        <p className="page-subtitle">
          Spot modules where knowledge is concentrated in a single contributor, using display names and short hashes—emails are never exposed.
        </p>
      </div>

      <div className="grid-auto-lg">
        <div className="card card-accent-left">
          <span style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--color-text-secondary)' }}>
            OWNERSHIP CONCENTRATION (HHI)
          </span>
          <div className="flex-row" style={{ alignItems: 'baseline', gap: '10px', marginTop: '4px' }}>
            <span style={{ fontSize: '30px', fontWeight: 700 }}>
              {ownershipData.overall_concentration_score}
              <span style={{ fontSize: '16px', color: 'var(--color-text-muted)' }}>/100</span>
            </span>
            <RiskBadge level={ownershipData.concentration_level} />
          </div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '6px' }}>
            Measures contributor distribution: &sum; (share<sub>i</sub>)&sup2; across source components.
          </div>
        </div>

        <div className="card card-high-left">
          <span style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--color-text-secondary)' }}>
            SOCIO-TECHNICAL RISK SCORE
          </span>
          <div className="flex-row" style={{ alignItems: 'baseline', gap: '10px', marginTop: '4px' }}>
            <span style={{ fontSize: '30px', fontWeight: 700 }}>
              {ownershipData.socio_technical_risk_score ?? ownershipData.overall_concentration_score}
              <span style={{ fontSize: '16px', color: 'var(--color-text-muted)' }}>/100</span>
            </span>
            <RiskBadge level={ownershipData.socio_technical_level ?? ownershipData.concentration_level} />
          </div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '6px' }}>
            Weights concentration by module criticality and single-author bottleneck vulnerability.
          </div>
        </div>
      </div>

      {ownershipData.formula_explanation && (
        <div className="card card-subtle" style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-secondary)' }}>
          <strong style={{ color: 'var(--color-accent-sky)', marginRight: '6px' }}>Methodological Distinction:</strong>
          {ownershipData.formula_explanation}
        </div>
      )}

      {barData.length > 0 && (
        <section className="card" aria-label="Contributor ownership share bar chart">
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, marginBottom: '12px' }}>
            Top Contributors by Commit Share (%)
          </h2>
          <div style={{ width: '100%', height: '260px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barData} margin={{ top: 8, right: 20, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
                <XAxis dataKey="name" tick={{ fill: 'var(--color-text-secondary)', fontSize: 12 }} />
                <YAxis domain={[0, 100]} tick={{ fill: 'var(--color-text-secondary)', fontSize: 12 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--color-bg-card-solid)',
                    border: '1px solid var(--color-border-strong)',
                    borderRadius: '8px',
                    color: 'var(--color-text-primary)',
                  }}
                />
                <Bar dataKey="share" name="Commit Share (%)" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {ownershipData.contributors_summary.length > 0 && (
        <div className="card">
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, marginBottom: '14px' }}>
            Contributors Summary (Anonymized)
          </h2>
          <div className="table-responsive">
            <table className="responsive-stack">
              <thead>
                <tr>
                  <th>Contributor</th>
                  <th>ID Hash</th>
                  <th>Commits</th>
                  <th>Share</th>
                  <th>Lines Added / Deleted</th>
                </tr>
              </thead>
              <tbody>
                {ownershipData.contributors_summary.slice(0, 15).map((c, idx) => (
                  <tr key={c.contributor_id || `${c.name}-${idx}`}>
                    <td data-label="Contributor">{c.name}</td>
                    <td data-label="ID Hash">
                      <code className="inline-code-pill">{c.contributor_id || 'N/A'}</code>
                    </td>
                    <td data-label="Commits">{c.commit_count}</td>
                    <td data-label="Share">{c.commit_percentage}%</td>
                    <td data-label="Lines">
                      +{c.lines_added} / -{c.lines_deleted}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="card">
        <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, marginBottom: '14px' }}>
          Module Criticality &amp; Knowledge Concentration Breakdown
        </h2>
        <div className="table-responsive">
          <table className="responsive-stack">
            <thead>
              <tr>
                <th>Source Subsystem</th>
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
                  <td data-label="Subsystem">
                    <code>{mod.module_path}</code>
                  </td>
                  <td data-label="Criticality">
                    <RiskBadge level={mod.criticality} />
                  </td>
                  <td data-label="Top Contributor">{mod.top_contributor}</td>
                  <td data-label="Share">
                    <div className="flex-row">
                      <div style={{ flex: 1, minWidth: '60px', height: '6px', background: 'var(--color-bg-elevated)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div
                          style={{
                            width: `${mod.top_contributor_share}%`,
                            height: '100%',
                            background: mod.top_contributor_share > 70 ? 'var(--color-risk-high)' : 'var(--color-accent-sky)',
                          }}
                        />
                      </div>
                      <span style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>{mod.top_contributor_share}%</span>
                    </div>
                  </td>
                  <td data-label="Concentration Risk">
                    <RiskBadge level={mod.knowledge_concentration_risk} />
                  </td>
                  <td data-label="Action">
                    <button
                      type="button"
                      onClick={() =>
                        onViewEvidence(
                          `Module Ownership: ${mod.module_path}`,
                          'Contributor Distribution & Evidence',
                          { criticality: mod.criticality, contributors: mod.contributors, evidence: mod.evidence }
                        )
                      }
                      className="btn btn-secondary btn-xs"
                    >
                      View Evidence
                    </button>
                  </td>
                </tr>
              ))}
              {ownershipData.modules.length === 0 && (
                <tr>
                  <td colSpan={6} style={{ textAlign: 'center', color: 'var(--color-text-muted)' }}>
                    No module-level ownership records found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default OwnershipRiskPage;
