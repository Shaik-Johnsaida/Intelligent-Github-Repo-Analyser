import React from 'react';
import { CheckCircle2, Circle, Loader2 } from 'lucide-react';

interface AnalysisStepperProps {
  stage: string;
  percent: number;
}

const STAGES = [
  { label: 'Clone & Fetch', threshold: 10 },
  { label: 'Scan Files', threshold: 25 },
  { label: 'AST Complexity', threshold: 40 },
  { label: 'Deps & Tests', threshold: 50 },
  { label: 'Git History', threshold: 65 },
  { label: 'Ownership & Graph', threshold: 75 },
  { label: 'Contracts', threshold: 88 },
  { label: 'Fingerprint & Rank', threshold: 96 },
  { label: 'Save Snapshot', threshold: 98 },
];

export const AnalysisStepper: React.FC<AnalysisStepperProps> = ({ stage, percent }) => {
  return (
    <section className="card progress-card" aria-live="polite" aria-label="Live analysis progress">
      <div className="flex-between" style={{ marginBottom: '10px' }}>
        <div className="flex-row">
          <Loader2 size={16} color="var(--color-accent-sky)" className="spin-icon" aria-hidden="true" />
          <span style={{ fontWeight: 600, fontSize: 'var(--text-base)' }}>
            {stage || 'Queued'}
          </span>
        </div>
        <span style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-secondary)', fontWeight: 700 }}>
          {Math.round(percent)}%
        </span>
      </div>

      <div
        className="progress-track"
        role="progressbar"
        aria-valuenow={Math.round(percent)}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div className="progress-fill" style={{ width: `${percent}%` }} />
      </div>

      <ol className="stepper-list" aria-label="Analysis pipeline stages">
        {STAGES.map((step, idx) => {
          const nextThreshold = STAGES[idx + 1]?.threshold ?? 100;
          const isDone = percent >= nextThreshold;
          const isActive = !isDone && percent >= step.threshold;
          return (
            <li
              key={step.label}
              className={`stepper-item ${isDone ? 'is-done' : isActive ? 'is-active' : ''}`}
            >
              {isDone ? (
                <CheckCircle2 size={14} aria-hidden="true" />
              ) : isActive ? (
                <Loader2 size={14} className="spin-icon" aria-hidden="true" />
              ) : (
                <Circle size={14} aria-hidden="true" />
              )}
              <span>{step.label}</span>
            </li>
          );
        })}
      </ol>
    </section>
  );
};
