import React, { useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from 'recharts';
import { ArrowUpRight, ArrowDownRight, Minus } from 'lucide-react';
import { EvidenceData, RiskTimelinePoint, RiskTimelineResponse } from '../types';
import { RiskBadge } from '../components/RiskBadge';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';
import { TermPopover } from '../components/TermPopover';

interface RiskEvolutionPageProps {
  timelineData: RiskTimelineResponse | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
  onViewEvidence: (title: string, category: string, evidence: EvidenceData) => void;
}

export const RiskEvolutionPage: React.FC<RiskEvolutionPageProps> = ({
  timelineData,
  isLoading,
  error,
  onRetry,
  onViewEvidence
}) => {
  const [selectedPeriod, setSelectedPeriod] = useState<string | null>(null);

  if (isLoading) return <PageSkeleton cards={3} />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!timelineData || timelineData.timeline.length === 0) {
    return (
      <EmptyState
        title="No historical timeline data available"
        description="Single-commit repositories may have limited historical evolution windows."
      />
    );
  }

  const chartData = timelineData.timeline.map((pt) => ({
    period: pt.period,
    risk_score: pt.risk_score,
    risk_delta: pt.risk_delta,
    commit_hash: pt.commit_hash || '',
  }));

  const inspectedPoint: RiskTimelinePoint | undefined =
    timelineData.timeline.find((p) => p.period === selectedPeriod) ||
    timelineData.timeline[timelineData.timeline.length - 1];

  return (
    <div className="page-stack">
      <div>
        <div className="page-eyebrow">Feature 3: Longitudinal Repository Mining</div>
        <div className="flex-row" style={{ gap: 'var(--space-3)' }}>
          <h1 className="page-title">Risk Evolution Timeline &amp; Root-Cause Analysis</h1>
          <TermPopover
            term="Period Velocity"
            explanation="Period Velocity measures short-term release stress within a calendar month (code churn, bug-fix commits, and single-author concentration), distinct from the overall repository snapshot score."
          />
        </div>
        <p className="page-subtitle">
          Track how monthly repository velocity risk rose or fell across past commits, and click any milestone to inspect correlated root causes.
        </p>
      </div>

      <div className="card card-accent-left" style={{ backgroundColor: 'var(--color-accent-soft)' }}>
        <div style={{ fontSize: 'var(--text-md)', fontWeight: 600, color: 'var(--color-accent-sky)', marginBottom: '4px' }}>
          Methodological Distinction: Overall Snapshot Risk vs. Period Velocity Risk
        </div>
        <p style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-secondary)' }}>
          The <strong>Overall Repository Risk Score</strong> (Feature 2) evaluates the current snapshot across 7 dimensions. In contrast, the <strong>Period Velocity Risk</strong> below measures short-term release volatility, churn intensity, defect repair pressure, and author concentration strictly within each calendar month.
        </p>
      </div>

      {/* Interactive Recharts Timeline Chart */}
      <section className="card" aria-label="Risk evolution interactive chart">
        <div className="flex-between" style={{ marginBottom: 'var(--space-3)' }}>
          <div>
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600 }}>
              {timelineData.overall_trend} TRAJECTORY
            </h2>
            <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
              {timelineData.trajectory_summary} Hover for details or select a period below for root-cause inspection.
            </p>
          </div>
          <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
            {timelineData.significant_shifts.length} significant shift(s)
          </span>
        </div>

        <div style={{ width: '100%', height: '260px' }}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={chartData}
              margin={{ top: 10, right: 20, left: 0, bottom: 0 }}
              onClick={(state) => {
                const activeLabel = state?.activeLabel;
                if (typeof activeLabel === 'string') {
                  setSelectedPeriod(activeLabel);
                }
              }}
            >
              <defs>
                <linearGradient id="riskEvoGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
              <XAxis dataKey="period" tick={{ fill: 'var(--color-text-secondary)', fontSize: 12 }} />
              <YAxis domain={[0, 100]} tick={{ fill: 'var(--color-text-secondary)', fontSize: 12 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'var(--color-bg-card-solid)',
                  border: '1px solid var(--color-border-strong)',
                  borderRadius: '8px',
                  color: 'var(--color-text-primary)',
                }}
              />
              <Area
                type="monotone"
                dataKey="risk_score"
                name="Velocity Risk"
                stroke="#0ea5e9"
                strokeWidth={2.5}
                fillOpacity={1}
                fill="url(#riskEvoGrad)"
                activeDot={{ r: 6 }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {inspectedPoint && (
          <div className="card card-subtle card-accent-left" style={{ marginTop: 'var(--space-4)' }}>
            <div className="flex-between">
              <div className="flex-row">
                <strong>Selected Period: {inspectedPoint.period}</strong>
                {inspectedPoint.commit_hash && (
                  <code className="inline-code-pill">{inspectedPoint.commit_hash}</code>
                )}
                <RiskBadge
                  level={inspectedPoint.risk_score >= 60 ? 'HIGH' : inspectedPoint.risk_score >= 35 ? 'MEDIUM' : 'LOW'}
                  label={`Score: ${inspectedPoint.risk_score}/100`}
                />
              </div>
              {inspectedPoint.root_cause_analysis.length > 0 && (
                <button
                  type="button"
                  onClick={() =>
                    onViewEvidence(
                      `Correlated Events: Milestone ${inspectedPoint.period}`,
                      'Window Commits & Churn Data',
                      inspectedPoint.root_cause_analysis
                    )
                  }
                  className="btn btn-outline btn-xs"
                >
                  Inspect Root Causes
                </button>
              )}
            </div>
            {inspectedPoint.shift_explanation && (
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', marginTop: '6px' }}>
                {inspectedPoint.shift_explanation}
              </p>
            )}
          </div>
        )}
      </section>

      <div className="card">
        <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, marginBottom: '16px' }}>
          Chronological Calendar Windows (Click any row to highlight)
        </h2>

        <div className="flex-col-md">
          {timelineData.timeline.map((point, idx) => {
            const isIncrease = point.risk_delta > 0;
            const isDecrease = point.risk_delta < 0;
            const isSelected = inspectedPoint?.period === point.period;

            return (
              <div
                key={point.period}
                className={`card card-subtle flex-between ${isSelected ? 'card-accent-left' : ''}`}
                style={{ alignItems: 'flex-start', cursor: 'pointer' }}
                onClick={() => setSelectedPeriod(point.period)}
              >
                <div style={{ minWidth: '88px', textAlign: 'center' }}>
                  <div style={{ fontSize: 'var(--text-xl)', fontWeight: 700 }}>
                    {point.risk_score}
                  </div>
                  <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-accent-sky)', fontWeight: 600 }}>
                    {point.period}
                  </div>
                  {idx > 0 && (
                    <div
                      className="flex-row"
                      style={{
                        justifyContent: 'center',
                        fontSize: 'var(--text-xs)',
                        fontWeight: 600,
                        marginTop: '2px',
                        color: isIncrease
                          ? 'var(--color-risk-high)'
                          : isDecrease
                            ? 'var(--color-risk-low)'
                            : 'var(--color-text-muted)',
                      }}
                    >
                      {isIncrease ? (
                        <ArrowUpRight size={12} aria-hidden="true" />
                      ) : isDecrease ? (
                        <ArrowDownRight size={12} aria-hidden="true" />
                      ) : (
                        <Minus size={12} aria-hidden="true" />
                      )}
                      <span>{point.risk_delta > 0 ? `+${point.risk_delta}` : point.risk_delta}</span>
                    </div>
                  )}
                </div>

                <div style={{ flex: 1, minWidth: '220px' }}>
                  <div className="flex-row" style={{ marginBottom: '4px' }}>
                    {point.commit_hash && (
                      <code className="inline-code-pill">commit {point.commit_hash}</code>
                    )}
                    <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                      Window ended {new Date(point.recorded_at).toLocaleDateString()}
                    </span>
                    {point.score_type && <RiskBadge level="NEUTRAL" label={point.score_type} />}
                  </div>

                  {point.shift_explanation && (
                    <p style={{ fontSize: 'var(--text-md)', marginTop: '4px', marginBottom: '8px' }}>
                      <strong>Signal Analysis:</strong> {point.shift_explanation}
                    </p>
                  )}

                  {point.root_cause_analysis && point.root_cause_analysis.length > 0 ? (
                    <div className="flex-col-sm" style={{ marginTop: '8px' }}>
                      {point.root_cause_analysis.map((cause, cIdx) => (
                        <div key={cIdx} style={{ fontSize: 'var(--text-md)' }}>
                          <span style={{ color: 'var(--color-accent-sky)', fontWeight: 600, fontSize: 'var(--text-xs)', textTransform: 'uppercase', marginRight: '6px' }}>
                            [{cause.association}]
                          </span>
                          <span>{cause.description}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
                      Routine revision activity with stable complexity metrics.
                    </div>
                  )}
                </div>

                {point.root_cause_analysis && point.root_cause_analysis.length > 0 && (
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      onViewEvidence(
                        `Correlated Events: Milestone ${point.period}`,
                        'Window Commits & Churn Data',
                        point.root_cause_analysis
                      );
                    }}
                    className="btn btn-secondary btn-sm"
                  >
                    View Evidence
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default RiskEvolutionPage;
