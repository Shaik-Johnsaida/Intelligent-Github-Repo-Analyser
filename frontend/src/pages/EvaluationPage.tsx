import React from 'react';
import { ShieldCheck } from 'lucide-react';
import { EvaluationResponse } from '../types';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';
import { TermPopover } from '../components/TermPopover';

interface EvaluationPageProps {
  evalData: EvaluationResponse | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
}

export const EvaluationPage: React.FC<EvaluationPageProps> = ({
  evalData,
  isLoading,
  error,
  onRetry,
}) => {
  if (isLoading) return <PageSkeleton cards={2} />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!evalData) {
    return (
      <EmptyState
        title="No evaluation data available"
        description="Analyze a repository with sufficient commit history to view cross-validation benchmarks."
      />
    );
  }

  return (
    <div className="page-stack">
      <div>
        <div className="page-eyebrow">Testing &amp; Accuracy</div>
        <div className="flex-row" style={{ gap: 'var(--space-3)' }}>
          <h1 className="page-title">Model Accuracy &amp; Benchmark Tests</h1>
          <TermPopover
            term="PR-AUC & F1-Score"
            explanation="F1 balances precision and recall on bug-prone files; PR-AUC measures precision-recall ranking quality across imbalanced datasets without target leakage."
          />
        </div>
        <p className="page-subtitle">
          Real test scores and benchmarks showing how accurately the analyzer predicts bugs and risks compared to simpler baselines.
        </p>
      </div>

      <div className="card card-accent-left" style={{ backgroundColor: 'rgba(56, 189, 248, 0.04)' }}>
        <div className="flex-row" style={{ marginBottom: '6px' }}>
          <ShieldCheck size={16} color="var(--color-accent-sky)" aria-hidden="true" />
          <span style={{ fontSize: 'var(--text-md)', fontWeight: 600, color: 'var(--color-accent-sky)' }}>
            Data Leakage Audit &amp; Experimental Integrity
          </span>
        </div>
        <p style={{ fontSize: 'var(--text-md)', color: 'var(--color-text-secondary)' }}>
          Target labels (<code>defect_fixes &gt; 0</code>) are strictly excluded from all feature spaces (code, process, ownership, dependencies). Normalization scalers are fitted strictly inside each training fold to rule out cross-validation leakage.
        </p>
      </div>

      <div
        className={`card ${evalData.is_experiment_valid ? 'card-success-left' : 'card-warning-left'}`}
        style={{
          backgroundColor: evalData.is_experiment_valid
            ? 'rgba(16, 185, 129, 0.05)'
            : 'rgba(245, 158, 11, 0.05)',
        }}
      >
        <div className="flex-between">
          <div
            style={{
              fontSize: 'var(--text-sm)',
              fontWeight: 600,
              color: evalData.is_experiment_valid ? 'var(--color-risk-low)' : 'var(--color-risk-medium)',
              textTransform: 'uppercase',
            }}
          >
            {evalData.is_experiment_valid
              ? 'Reproducible Empirical Validation (5-Fold Stratified CV)'
              : 'Data Limitation Notice'}
          </div>
          <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
            Dataset: {evalData.sample_size} source components ({evalData.positive_labels} positive, {evalData.negative_labels} negative)
          </span>
        </div>
        <p style={{ fontSize: 'var(--text-base)', color: 'var(--color-text-primary)', marginTop: '6px' }}>
          {evalData.conclusion}
        </p>
      </div>

      {evalData.is_experiment_valid && evalData.baselines && evalData.baselines.length > 0 && (
        <div className="card">
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, color: 'var(--color-text-primary)', marginBottom: '14px' }}>
            Reference Baselines (Non-Trivial Benchmark)
          </h2>
          <div className="table-responsive">
            <table className="responsive-stack">
              <thead>
                <tr>
                  <th>Baseline Strategy</th>
                  <th>Methodology / Description</th>
                  <th>Baseline F1-Score</th>
                </tr>
              </thead>
              <tbody>
                {evalData.baselines.map((b, idx) => (
                  <tr key={idx}>
                    <td data-label="Strategy" style={{ fontWeight: 600, color: 'var(--color-text-secondary)' }}>
                      {b.baseline_name}
                    </td>
                    <td data-label="Description" style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>
                      {b.description}
                    </td>
                    <td data-label="F1-Score">
                      <code>{b.f1_score}</code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {evalData.is_experiment_valid && evalData.ablation_results.length > 0 && (
        <div className="card">
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600, color: 'var(--color-text-primary)', marginBottom: '14px' }}>
            Empirical Ablation Performance Matrix (Stratified K-Fold CV)
          </h2>
          <div className="table-responsive">
            <table className="responsive-stack">
              <thead>
                <tr>
                  <th>Model Architecture / Subset</th>
                  <th>Signal Scope</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1-Score</th>
                  <th>PR-AUC</th>
                  <th>ROC-AUC</th>
                  <th>Brier Loss</th>
                </tr>
              </thead>
              <tbody>
                {evalData.ablation_results.map((m, idx) => {
                  const isFull = idx === evalData.ablation_results.length - 1;
                  return (
                    <tr key={idx} style={{ background: isFull ? 'rgba(2, 132, 199, 0.08)' : 'transparent' }}>
                      <td data-label="Model" style={{ fontWeight: isFull ? 700 : 500, color: isFull ? 'var(--color-accent-sky)' : 'var(--color-text-primary)' }}>
                        {m.model_variant} {isFull && '(Proposed Multi-Signal)'}
                      </td>
                      <td data-label="Scope" style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)' }}>
                        {m.description}
                      </td>
                      <td data-label="Precision">{m.precision}</td>
                      <td data-label="Recall">{m.recall}</td>
                      <td data-label="F1-Score">
                        <strong style={{ color: isFull ? 'var(--color-risk-low)' : 'var(--color-text-primary)' }}>
                          {m.f1_score}
                        </strong>
                      </td>
                      <td data-label="PR-AUC">{m.pr_auc ?? 'N/A'}</td>
                      <td data-label="ROC-AUC">{m.roc_auc}</td>
                      <td data-label="Brier Loss" style={{ color: 'var(--color-text-muted)' }}>
                        {m.brier_score}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="card card-subtle">
        <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 600, color: 'var(--color-text-primary)', marginBottom: '8px' }}>
          Experimental Protocol Standards &amp; Leakage Defenses
        </h2>
        <ul className="flex-col-sm" style={{ paddingLeft: '18px', fontSize: 'var(--text-md)', color: 'var(--color-text-secondary)' }}>
          <li>Target labels use verified historical defect remediation records (commit messages linking to issue closures).</li>
          <li>Feature vectors strictly omit defect counts, defect ratios, and defect fix indicators to guarantee zero target leakage.</li>
          <li>All feature standardization (StandardScaler) is isolated strictly inside each training fold.</li>
          <li>Ablation claims are evaluated using reproducible 5-fold stratified cross-validation on extracted source components.</li>
          <li>Repositories with insufficient file counts or single-class distributions explicitly withhold numerical percentage claims.</li>
        </ul>
      </div>
    </div>
  );
};

export default EvaluationPage;
