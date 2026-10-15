import React, { useState } from 'react';
import { Zap, AlertTriangle, FileCode, CheckCircle, Search, Layers, ShieldCheck } from 'lucide-react';
import { ChangeImpactPrediction } from '../types';

interface ChangeImpactPageProps {
  predictions: ChangeImpactPrediction[];
  onPredict: (file: string) => void;
  isLoading: boolean;
  onViewEvidence: (title: string, category: string, evidence: any) => void;
}

export const ChangeImpactPage: React.FC<ChangeImpactPageProps> = ({
  predictions,
  onPredict,
  isLoading,
  onViewEvidence
}) => {
  const [selectedFile, setSelectedFile] = useState('');
  const activePred = predictions.find(p => p.target_file === selectedFile) || predictions[0];

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedFile.trim()) {
      onPredict(selectedFile.trim());
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Title */}
      <div>
        <div style={{ fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--accent-sky)', fontWeight: 600 }}>
          Feature 1: ML Repository Mining
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '2px' }}>
          Historical Risk &times; Change-Impact Prediction
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
          Estimates the risk and blast radius of modifying a file/module based on historical churn, defect-fix couplings, and AST structural dependencies.
        </p>
      </div>

      {/* Target File Input */}
      <div className="card">
        <form onSubmit={handleSearch} style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
          <input
            type="text"
            placeholder="Enter file path to predict impact (e.g. app/api/routes.py)"
            value={selectedFile}
            onChange={(e) => setSelectedFile(e.target.value)}
            style={{
              flex: 1,
              minWidth: '280px',
              padding: '10px 14px',
              fontSize: '14px',
              backgroundColor: '#090d14',
              border: '1px solid var(--border-color)',
              borderRadius: 'var(--btn-radius)',
              color: '#ffffff',
              outline: 'none'
            }}
          />
          <button type="submit" disabled={isLoading} className="btn btn-primary">
            <Search size={14} />
            <span>Predict Impact</span>
          </button>
        </form>

        {predictions.length > 0 && (
          <div style={{ marginTop: '14px', display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Quick Select:</span>
            {predictions.slice(0, 5).map(p => (
              <button
                key={p.target_file}
                onClick={() => { setSelectedFile(p.target_file); }}
                style={{
                  background: activePred?.target_file === p.target_file ? '#1e293b' : '#0d131f',
                  border: '1px solid var(--border-color)',
                  color: activePred?.target_file === p.target_file ? 'var(--accent-sky)' : 'var(--text-secondary)',
                  padding: '4px 10px',
                  borderRadius: '4px',
                  fontSize: '12px',
                  cursor: 'pointer'
                }}
              >
                {p.target_file}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Prediction Output Card */}
      {activePred ? (
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '14px' }}>
            <div>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Target Component</span>
              <div style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', wordBreak: 'break-all' }}>
                {activePred.target_file}
              </div>
            </div>
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
              <span className={`risk-badge ${activePred.confidence}`}>
                CONFIDENCE: {activePred.confidence}
              </span>
              <span className={`risk-badge ${activePred.risk_level}`}>
                {activePred.risk_level} RISK ({activePred.risk_score}/100)
              </span>
            </div>
          </div>

          {/* Explanation */}
          <div style={{
            padding: '14px 16px',
            backgroundColor: '#0d131f',
            border: '1px solid var(--border-color)',
            borderRadius: '6px',
            fontSize: '14px',
            color: 'var(--text-primary)',
            lineHeight: 1.5
          }}>
            {activePred.explanation}
          </div>

          {/* Scope and Factors Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
            <div className="card" style={{ background: '#0d131f' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                ESTIMATED CHANGE SCOPE
              </div>
              <div style={{ fontSize: '16px', fontWeight: 600, color: 'var(--accent-sky)' }}>
                {activePred.estimated_change_scope} BLAST RADIUS
              </div>
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
                {activePred.predicted_affected_files.length} potentially affected files identified.
              </div>
            </div>

            <div className="card" style={{ background: '#0d131f' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                CONTRIBUTING FACTORS
              </div>
              <ul style={{ paddingLeft: '16px', display: 'flex', flexDirection: 'column', gap: '4px', fontSize: '12px', color: 'var(--text-primary)' }}>
                {activePred.contributing_factors.map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Potentially Affected Files Table */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <h3 style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc' }}>
                Predicted Affected Components &amp; Couplings
              </h3>
              <button
                onClick={() => onViewEvidence(
                  `Change Impact: ${activePred.target_file}`,
                  'Historical & Structural Signals',
                  activePred.historical_evidence
                )}
                className="btn btn-outline"
                style={{ padding: '4px 10px', fontSize: '12px' }}
              >
                View Evidence
              </button>
            </div>
            <div className="table-responsive">
              <table>
                <thead>
                  <tr>
                    <th>Component Path</th>
                    <th>Coupling Mechanism</th>
                    <th>Blast Radius Categorization</th>
                  </tr>
                </thead>
                <tbody>
                  {activePred.predicted_affected_files.map((file, idx) => (
                    <tr key={idx}>
                      <td><code>{file}</code></td>
                      <td>Co-Change Coupling / AST Dependency</td>
                      <td><span className="risk-badge MEDIUM">Potentially Affected</span></td>
                    </tr>
                  ))}
                  {activePred.predicted_affected_files.length === 0 && (
                    <tr>
                      <td colSpan={3} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>
                        No cascade dependents detected (isolated change scope).
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
          Select or enter a file path above to generate a change-impact prediction.
        </div>
      )}
    </div>
  );
};
