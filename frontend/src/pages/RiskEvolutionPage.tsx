import React from 'react';
import { TrendingUp, ArrowUpRight, ArrowDownRight, Minus, AlertCircle } from 'lucide-react';
import { RiskTimelineResponse } from '../types';

interface RiskEvolutionPageProps {
  timelineData: RiskTimelineResponse | null;
  onViewEvidence: (title: string, category: string, evidence: any) => void;
}

export const RiskEvolutionPage: React.FC<RiskEvolutionPageProps> = ({
  timelineData,
  onViewEvidence
}) => {
  if (!timelineData || timelineData.timeline.length === 0) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
        No historical timeline data available for this repository.
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Feature 3: Longitudinal Repository Mining
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Risk Evolution Timeline &amp; Root-Cause Analysis
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Tracks repository risk progression across unique calendar windows (YYYY-MM) and correlates shifts with non-causal evidence.
        </p>
      </div>

      {/* Methodological Distinction Box (P0.2) */}
      <div className="card" style={{ borderLeft: '4px solid var(--accent-sky)', backgroundColor: 'rgba(56, 189, 248, 0.04)' }}>
        <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--accent-sky)', marginBottom: '4px' }}>
          Methodological Distinction: Overall Snapshot Risk vs. Period Velocity Risk
        </div>
        <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          The <strong>Overall Repository Risk Score</strong> (Feature 2) represents a comprehensive 7-dimension architectural, socio-technical, and test health evaluation of the repository snapshot. In contrast, the <strong>Period Velocity Risk</strong> below measures short-term release volatility, churn intensity, defect repair pressure, and author concentration <em>strictly within each individual calendar month</em>.
        </p>
      </div>

      {/* Trajectory Header */}
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)', fontWeight: 600 }}>
            MATHEMATICALLY DERIVED TRAJECTORY
          </span>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '4px' }}>
            <span style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc' }}>
              {timelineData.overall_trend} TRAJECTORY
            </span>
          </div>
          <div style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '4px' }}>
            {timelineData.trajectory_summary}
          </div>
        </div>
        <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
          {timelineData.significant_shifts.length} significant risk shifts recorded
        </div>
      </div>

      {/* Visual Timeline Milestones */}
      <div className="card">
        <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginBottom: '16px' }}>
          Chronological Calendar Windows &amp; Velocity Scores
        </h3>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {timelineData.timeline.map((point, idx) => {
            const isIncrease = point.risk_delta > 0;
            const isDecrease = point.risk_delta < 0;

            return (
              <div
                key={point.period}
                style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '16px',
                  padding: '16px',
                  backgroundColor: '#0d131f',
                  border: '1px solid var(--border-color)',
                  borderRadius: '6px'
                }}
              >
                {/* Score Pill / Box */}
                <div style={{ minWidth: '85px', textAlign: 'center' }}>
                  <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc' }}>
                    {point.risk_score}
                  </div>
                  <div style={{ fontSize: '12px', color: 'var(--accent-sky)', fontWeight: 600 }}>
                    {point.period}
                  </div>
                  {idx > 0 && (
                    <div style={{
                      fontSize: '11px',
                      fontWeight: 600,
                      marginTop: '2px',
                      color: isIncrease ? 'var(--risk-high)' : isDecrease ? 'var(--risk-low)' : 'var(--text-muted)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center'
                    }}>
                      {isIncrease ? <ArrowUpRight size={12} /> : isDecrease ? <ArrowDownRight size={12} /> : <Minus size={12} />}
                      {point.risk_delta > 0 ? `+${point.risk_delta}` : point.risk_delta}
                    </div>
                  )}
                </div>

                {/* Milestone Details */}
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                    {point.commit_hash && (
                      <code style={{ fontSize: '11px', padding: '1px 6px', background: '#111827', borderRadius: '4px', border: '1px solid var(--border-color)' }}>
                        commit {point.commit_hash}
                      </code>
                    )}
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                      Window ended {new Date(point.recorded_at).toLocaleDateString()}
                    </span>
                    {point.score_type && (
                      <span className="risk-badge" style={{ background: '#1e293b', fontSize: '10px', color: 'var(--text-secondary)' }}>
                        {point.score_type}
                      </span>
                    )}
                  </div>

                  {/* Explicit Monthly Shift Explanation (P0.2) */}
                  {point.shift_explanation && (
                    <div style={{ fontSize: '13px', color: 'var(--text-primary)', marginTop: '4px', marginBottom: '8px', lineHeight: 1.4 }}>
                      <strong>Signal Analysis:</strong> {point.shift_explanation}
                    </div>
                  )}

                  {/* Correlated Root Causes */}
                  {point.root_cause_analysis && point.root_cause_analysis.length > 0 ? (
                    <div style={{ marginTop: '8px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      {point.root_cause_analysis.map((cause, cIdx) => (
                        <div key={cIdx} style={{ fontSize: '13px', color: 'var(--text-primary)', display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
                          <span style={{ color: 'var(--accent-sky)', fontWeight: 600, fontSize: '11px', textTransform: 'uppercase' }}>
                            [{cause.association}]
                          </span>
                          <span>{cause.description}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                      Routine revision activity with stable complexity metrics.
                    </div>
                  )}
                </div>

                {/* Evidence Button */}
                {point.root_cause_analysis && point.root_cause_analysis.length > 0 && (
                  <button
                    onClick={() => onViewEvidence(
                      `Correlated Events: Milestone ${point.period}`,
                      'Window Commits & Churn Data',
                      point.root_cause_analysis
                    )}
                    className="btn btn-secondary"
                    style={{ padding: '4px 10px', fontSize: '12px' }}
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
