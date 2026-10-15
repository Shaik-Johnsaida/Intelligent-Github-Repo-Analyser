import React from 'react';
import { Scale, CheckCircle2, TrendingUp, ShieldAlert } from 'lucide-react';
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
          Empirically demonstrates how combining orthogonal signals (AST complexity, git churn, ownership silos, dependency surfaces) improves risk prediction over code-only heuristics.
        </p>
      </div>

      {/* Conclusion Card */}
      <div className="card" style={{ borderLeft: '4px solid var(--accent-sky)', backgroundColor: 'rgba(2, 132, 199, 0.05)' }}>
        <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--accent-sky)', textTransform: 'uppercase' }}>
          Key Research Takeaway
        </div>
        <p style={{ fontSize: '14px', color: '#f8fafc', marginTop: '4px', lineHeight: 1.5 }}>
          {evalData.conclusion}
        </p>
      </div>

      {/* Comparative Ablation Table */}
      <div className="card">
        <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#f8fafc', marginBottom: '14px' }}>
          Ablation Performance Matrix (Incremental Signal Fusion)
        </h3>
        <div className="table-responsive">
          <table>
            <thead>
              <tr>
                <th>Model Architecture / Evidence Subset</th>
                <th>Signal Scope</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1-Score</th>
                <th>ROC-AUC</th>
                <th>Brier Score</th>
              </tr>
            </thead>
            <tbody>
              {evalData.ablation_results.map((m, idx) => {
                const isFull = idx === evalData.ablation_results.length - 1;
                return (
                  <tr key={idx} style={{ background: isFull ? 'rgba(2, 132, 199, 0.08)' : 'transparent' }}>
                    <td style={{ fontWeight: isFull ? 700 : 500, color: isFull ? 'var(--accent-sky)' : '#f8fafc' }}>
                      {m.model_variant} {isFull && '(Proposed)'}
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
                    <td>{m.roc_auc}</td>
                    <td style={{ color: 'var(--text-muted)' }}>{m.brier_score}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Research Methodology Notes */}
      <div className="card" style={{ background: '#0d131f' }}>
        <h3 style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>
          Methodological Soundness &amp; Ground Truth
        </h3>
        <ul style={{ paddingLeft: '18px', fontSize: '13px', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <li>Ground truth risk labels are computed from historical bug-fixing commits and recurring churn hotspots.</li>
          <li>Baseline models (Code-only) simulate traditional static linters and cyclomatic complexity measures.</li>
          <li>Multi-signal fusion validates that historical co-changes and developer knowledge concentration provide significant orthogonal predictive power.</li>
        </ul>
      </div>
    </div>
  );
};
