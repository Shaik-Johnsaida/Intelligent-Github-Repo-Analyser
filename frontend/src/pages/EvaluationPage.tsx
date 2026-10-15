import React from 'react';
import { Scale, CheckCircle2, AlertTriangle, ShieldCheck } from 'lucide-react';
import { EvaluationResponse } from '../types';

interface EvaluationPageProps {
  evalData: EvaluationResponse | null;
}

export const EvaluationPage: React.FC<EvaluationPageProps> = ({ evalData }) => {
  if (!evalData) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
        No evaluation data available.
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Research &amp; Empirical Methodology
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Model Evaluation &amp; Multi-Signal Ablation Study
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Reproducible 5-fold cross-validated evaluation comparing orthogonal evidence subsets against full multi-signal fusion.
        </p>
      </div>

      {/* Data Leakage Audit Card (P0.1) */}
      <div className="card" style={{ borderLeft: '4px solid var(--accent-sky)', backgroundColor: 'rgba(56, 189, 248, 0.04)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
          <ShieldCheck size={16} color="var(--accent-sky)" />
          <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--accent-sky)' }}>
            Data Leakage Audit &amp; Experimental Integrity
          </span>
        </div>
        <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5, margin: 0 }}>
          Target labels (<code>defect_fixes &gt; 0</code>) are strictly excluded from all feature spaces (code, process, ownership, dependencies). Normalization scalers are fitted strictly inside each training fold to rule out cross-validation leakage.
        </p>
      </div>

      {/* Validation Status Card */}
      <div className="card" style={{
        borderLeft: evalData.is_experiment_valid ? '4px solid var(--risk-low)' : '4px solid var(--risk-medium)',
        backgroundColor: evalData.is_experiment_valid ? 'rgba(16, 185, 129, 0.05)' : 'rgba(245, 158, 11, 0.05)'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
          <div style={{ fontSize: '12px', fontWeight: 600, color: evalData.is_experiment_valid ? 'var(--risk-low)' : 'var(--risk-medium)', textTransform: 'uppercase' }}>
            {evalData.is_experiment_valid ? 'Reproducible Empirical Validation (5-Fold Stratified CV)' : 'Data Limitation Notice'}
          </div>
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            Dataset: {evalData.sample_size} source components ({evalData.positive_labels} positive, {evalData.negative_labels} negative)
          </span>
        </div>
        <p style={{ fontSize: '14px', color: '#f8fafc', marginTop: '6px', lineHeight: 1.5 }}>
          {evalData.conclusion}
        </p>
      </div>

      {/* Simple Baselines Table */}
      {evalData.is_experiment_valid && evalData.baselines && evalData.baselines.length > 0 && (
        <div className="card">
          <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginBottom: '14px' }}>
            Reference Baselines (Non-Trivial Benchmark)
          </h3>
          <div className="table-responsive">
            <table>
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
                    <td style={{ fontWeight: 600, color: 'var(--text-secondary)' }}>{b.baseline_name}</td>
                    <td style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{b.description}</td>
                    <td><code>{b.f1_score}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Comparative Ablation Table */}
      {evalData.is_experiment_valid && evalData.ablation_results.length > 0 && (
        <div className="card">
          <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginBottom: '14px' }}>
            Empirical Ablation Performance Matrix (Stratified K-Fold CV)
          </h3>
          <div className="table-responsive">
            <table>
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
                      <td style={{ fontWeight: isFull ? 700 : 500, color: isFull ? 'var(--accent-sky)' : '#f8fafc' }}>
                        {m.model_variant} {isFull && '(Proposed Multi-Signal)'}
                      </td>
                      <td style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                        {m.description}
                      </td>
                      <td>{m.precision}</td>
                      <td>{m.recall}</td>
                      <td>
                        <strong style={{ color: isFull ? 'var(--risk-low)' : 'var(--text-primary)' }}>
                          {m.f1_score}
                        </strong>
                      </td>
                      <td>{m.pr_auc ?? 'N/A'}</td>
                      <td>{m.roc_auc}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{m.brier_score}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Research Methodology Notes */}
      <div className="card" style={{ background: '#0d131f' }}>
        <h3 style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
          Experimental Protocol Standards &amp; Leakage Defenses
        </h3>
        <ul style={{ paddingLeft: '18px', fontSize: '13px', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <li>Target labels use verified historical defect remediation records (commit messages linking to issue closures).</li>
          <li>Feature vectors strictly omit defect counts, defect ratios, and defect fix indicators to guarantee zero target leakage.</li>
          <li>All feature standardization (StandardScaler) is isolated strictly inside each training fold.</li>
          <li>Ablation claims are evaluated using reproducible 5-fold stratified cross-validation on the extracted source components.</li>
          <li>Repositories with insufficient file counts or single-class distributions explicitly withhold numerical percentage claims.</li>
        </ul>
      </div>
    </div>
  );
};
