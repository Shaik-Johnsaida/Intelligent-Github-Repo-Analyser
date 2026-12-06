import React, { useMemo, useState } from 'react';
import { AlertTriangle, Search } from 'lucide-react';
import { ChangeImpactPrediction, EvidenceData } from '../types';
import { RiskBadge } from '../components/RiskBadge';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';
import { TermPopover } from '../components/TermPopover';

interface ChangeImpactPageProps {
  predictions: ChangeImpactPrediction[];
  availableFiles: string[];
  onPredict: (file: string) => void;
  isLoading: boolean;
  isPageLoading: boolean;
  error: string | null;
  onRetry: () => void;
  onViewEvidence: (title: string, category: string, evidence: EvidenceData) => void;
}

export const ChangeImpactPage: React.FC<ChangeImpactPageProps> = ({
  predictions,
  availableFiles,
  onPredict,
  isLoading,
  isPageLoading,
  error,
  onRetry,
  onViewEvidence
}) => {
  const [selectedFile, setSelectedFile] = useState('');
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [inputError, setInputError] = useState<string | null>(null);

  const suggestions = useMemo(() => {
    const q = selectedFile.trim().toLowerCase();
    const pool = Array.from(new Set([...predictions.map((p) => p.target_file), ...availableFiles]));
    if (!q) return pool.slice(0, 12);
    return pool.filter((f) => f.toLowerCase().includes(q)).slice(0, 12);
  }, [selectedFile, predictions, availableFiles]);

  if (isPageLoading) return <PageSkeleton cards={2} />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;

  const activePred = predictions.find((p) => p.target_file === selectedFile) || predictions[0];

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile.trim()) {
      setInputError('Please specify a file path (e.g. app/main.py) to predict impact.');
      return;
    }
    setInputError(null);
    setShowSuggestions(false);
    onPredict(selectedFile.trim());
  };

  const handlePickSuggestion = (filePath: string) => {
    setSelectedFile(filePath);
    setInputError(null);
    setShowSuggestions(false);
    onPredict(filePath);
  };

  return (
    <div className="page-stack">
      <div>
        <div className="page-eyebrow">Feature 1: Bug &amp; Blast Radius Check</div>
        <div className="flex-row" style={{ gap: 'var(--space-3)' }}>
          <h1 className="page-title">Change Impact Prediction</h1>
          <TermPopover
            term="Co-Change Coupling"
            explanation="Two files have co-change coupling when historical git commits frequently modify them together, suggesting hidden or logical dependencies."
          />
        </div>
        <p className="page-subtitle">
          See which files could break before you make edits. Start typing a repository file path to autocomplete and inspect its predicted blast radius.
        </p>
      </div>

      <div className="card">
        <form onSubmit={handleSearch} className="hero-form" noValidate>
          <div className="autocomplete-wrap">
            <label htmlFor="target-file-input" className="sr-only">
              Target file path
            </label>
            <input
              id="target-file-input"
              type="text"
              role="combobox"
              aria-expanded={showSuggestions && suggestions.length > 0}
              aria-autocomplete="list"
              aria-controls="change-impact-suggestions"
              placeholder="Search repository file path (e.g. app/main.py)"
              value={selectedFile}
              onFocus={() => setShowSuggestions(true)}
              onBlur={() => window.setTimeout(() => setShowSuggestions(false), 150)}
              onChange={(e) => {
                setSelectedFile(e.target.value);
                setShowSuggestions(true);
                if (inputError) setInputError(null);
              }}
              aria-invalid={Boolean(inputError)}
              className={`input-control ${inputError ? 'has-error' : ''}`}
              style={{ width: '100%' }}
            />

            {showSuggestions && suggestions.length > 0 && (
              <ul id="change-impact-suggestions" role="listbox" className="autocomplete-list">
                {suggestions.map((filePath) => (
                  <li key={filePath} role="option" aria-selected={selectedFile === filePath}>
                    <button
                      type="button"
                      className="autocomplete-item"
                      onMouseDown={(e) => {
                        e.preventDefault();
                        handlePickSuggestion(filePath);
                      }}
                    >
                      {filePath}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <button type="submit" disabled={isLoading} className="btn btn-primary">
            <Search size={14} aria-hidden="true" />
            <span>{isLoading ? 'Predicting...' : 'Predict Impact'}</span>
          </button>
        </form>

        {inputError && (
          <div className="input-error-text" role="alert">
            <AlertTriangle size={14} aria-hidden="true" />
            <span>{inputError}</span>
          </div>
        )}

        {predictions.length > 0 && (
          <div className="flex-row" style={{ marginTop: '14px' }}>
            <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>Quick Select:</span>
            {predictions.slice(0, 6).map((p) => (
              <button
                key={p.target_file}
                type="button"
                onClick={() => setSelectedFile(p.target_file)}
                className={`btn btn-xs ${activePred?.target_file === p.target_file ? 'btn-outline' : 'btn-secondary'}`}
              >
                {p.target_file}
              </button>
            ))}
          </div>
        )}
      </div>

      {activePred ? (
        <div className="card flex-col-md" style={{ gap: 'var(--space-5)' }}>
          <div className="flex-between">
            <div>
              <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>Target Component</span>
              <div style={{ fontSize: 'var(--text-xl)', fontWeight: 700, wordBreak: 'break-all' }}>
                {activePred.target_file}
              </div>
            </div>
            <div className="flex-row">
              <RiskBadge level={activePred.confidence} label={`CONFIDENCE: ${activePred.confidence}`} />
              <RiskBadge level={activePred.risk_level} label={`${activePred.risk_level} RISK (${activePred.risk_score}/100)`} />
            </div>
          </div>

          <div className="card card-subtle" style={{ padding: '14px 16px' }}>
            {activePred.explanation}
          </div>

          <div className="grid-auto-md">
            <div className="card card-subtle">
              <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '8px' }}>
                ESTIMATED CHANGE SCOPE
              </div>
              <div style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-accent-sky)' }}>
                {activePred.estimated_change_scope} BLAST RADIUS
              </div>
              <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '4px' }}>
                {activePred.predicted_affected_files.length} potentially affected files identified.
              </div>
            </div>

            <div className="card card-subtle">
              <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '8px' }}>
                CONTRIBUTING FACTORS
              </div>
              <ul className="flex-col-sm" style={{ paddingLeft: '16px', fontSize: 'var(--text-sm)' }}>
                {activePred.contributing_factors.map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
            </div>
          </div>

          <div>
            <div className="flex-between" style={{ marginBottom: '8px' }}>
              <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 600 }}>
                Predicted Affected Components &amp; Couplings
              </h2>
              <button
                type="button"
                onClick={() =>
                  onViewEvidence(
                    `Change Impact: ${activePred.target_file}`,
                    'Historical & Structural Signals',
                    activePred.historical_evidence
                  )
                }
                className="btn btn-outline btn-sm"
              >
                View Evidence
              </button>
            </div>
            <div className="table-responsive">
              <table className="responsive-stack">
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
                      <td data-label="Component Path">
                        <code>{file}</code>
                      </td>
                      <td data-label="Coupling">Co-Change Coupling / AST Dependency</td>
                      <td data-label="Category">
                        <RiskBadge level="MEDIUM" label="Potentially Affected" />
                      </td>
                    </tr>
                  ))}
                  {activePred.predicted_affected_files.length === 0 && (
                    <tr>
                      <td colSpan={3} style={{ textAlign: 'center', color: 'var(--color-text-muted)' }}>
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
        <EmptyState
          title="No change-impact predictions yet"
          description="Select a file above or enter a repository file path to inspect its predicted blast radius."
        />
      )}
    </div>
  );
};

export default ChangeImpactPage;
