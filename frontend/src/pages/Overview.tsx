import React, { useState } from 'react';
import {
  ShieldAlert,
  GitCommit,
  FileCode,
  Users,
  TestTube2,
  Package,
  ArrowRight,
  Loader2,
  AlertTriangle,
  FileCheck,
  GitBranch
} from 'lucide-react';
import { RepositoryDetail } from '../types';

interface OverviewProps {
  repo: RepositoryDetail | null;
  onAnalyze: (url: string) => void;
  isLoading: boolean;
  setCurrentTab: (tab: string) => void;
}

export const Overview: React.FC<OverviewProps> = ({
  repo,
  onAnalyze,
  isLoading,
  setCurrentTab,
}) => {
  const [repoInput, setRepoInput] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (repoInput.trim()) {
      onAnalyze(repoInput.trim());
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
      {/* Hero Section (Strict Rule 5: Improved non-vague hero text) */}
      <div className="card" style={{
        background: 'linear-gradient(180deg, #111827 0%, #0d131f 100%)',
        borderColor: '#1f293d',
        padding: '32px'
      }}>
        <div style={{ maxWidth: '820px' }}>
          <div style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '8px',
            padding: '4px 10px',
            background: 'rgba(2, 132, 199, 0.12)',
            border: '1px solid rgba(2, 132, 199, 0.3)',
            borderRadius: '4px',
            color: 'var(--accent-sky)',
            fontSize: '12px',
            fontWeight: 600,
            marginBottom: '16px'
          }}>
            MULTI-SIGNAL REPOSITORY INTELLIGENCE
          </div>
          <h1 style={{ fontSize: '28px', fontWeight: 700, color: '#f8fafc', lineHeight: 1.25, marginBottom: '12px' }}>
            Repository-Level Risk Intelligence Through Evidence Fusion
          </h1>
          <p style={{ fontSize: '15px', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '24px' }}>
            Empirical software-mining platform synthesizing AST structural complexity, Git commit churn, contributor ownership silos, dependency surfaces, and cross-artifact contract consistency.
          </p>

          {/* Repo Input Form */}
          <form onSubmit={handleSubmit} style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
            <input
              type="text"
              placeholder="Enter GitHub URL (e.g. https://github.com/pallets/flask) or local directory"
              value={repoInput}
              onChange={(e) => setRepoInput(e.target.value)}
              style={{
                flex: 1,
                minWidth: '320px',
                padding: '10px 14px',
                fontSize: '14px',
                backgroundColor: '#090d14',
                border: '1px solid var(--border-color)',
                borderRadius: 'var(--btn-radius)',
                color: '#ffffff',
                outline: 'none'
              }}
            />
            <button
              type="submit"
              disabled={isLoading || !repoInput.trim()}
              className="btn btn-primary"
              style={{ padding: '10px 20px' }}
            >
              {isLoading ? (
                <>
                  <Loader2 size={16} className="animate-spin" />
                  <span>Processing...</span>
                </>
              ) : (
                <>
                  <span>Analyze Repository</span>
                  <ArrowRight size={16} />
                </>
              )}
            </button>
          </form>
        </div>
      </div>

      {/* Progress Banner if repo is analyzing */}
      {repo && repo.status === 'analyzing' && (
        <div className="card" style={{ borderColor: 'var(--accent-blue)', backgroundColor: 'rgba(2, 132, 199, 0.05)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Loader2 size={16} color="var(--accent-sky)" style={{ animation: 'spin 1s linear infinite' }} />
              <span style={{ fontWeight: 600, fontSize: '14px' }}>{repo.progress_stage}</span>
            </div>
            <span style={{ fontSize: '13px', color: 'var(--text-secondary)', fontWeight: 600 }}>{repo.progress_percent}%</span>
          </div>
          <div style={{ height: '6px', backgroundColor: '#1e293b', borderRadius: '3px', overflow: 'hidden' }}>
            <div style={{
              height: '100%',
              width: `${repo.progress_percent}%`,
              backgroundColor: 'var(--accent-sky)',
              transition: 'width 0.3s ease'
            }} />
          </div>
        </div>
      )}

      {/* Initial Empty State before User Provides URL */}
      {!repo && (
        <div className="card" style={{
          textAlign: 'center',
          padding: '48px 24px',
          backgroundColor: '#0d131f',
          border: '1px dashed var(--border-color)',
          borderRadius: '8px',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: '12px'
        }}>
          <div style={{
            background: 'rgba(2, 132, 199, 0.1)',
            border: '1px solid rgba(2, 132, 199, 0.3)',
            borderRadius: '6px',
            padding: '12px',
            color: 'var(--accent-sky)'
          }}>
            <GitBranch size={28} />
          </div>
          <h2 style={{ fontSize: '18px', fontWeight: 600, color: '#f8fafc' }}>
            Awaiting Repository Specification
          </h2>
          <p style={{ fontSize: '14px', color: 'var(--text-secondary)', maxWidth: '520px', lineHeight: 1.5 }}>
            Please enter a GitHub repository URL (e.g. <code>https://github.com/pallets/flask</code>) or a local repository path in the field above to start the analysis. Details and the 7 core intelligence metrics will display once analyzed.
          </p>
        </div>
      )}

      {/* Repository Executive Summary if loaded */}
      {repo && repo.status === 'completed' && (
        <>
          {/* Key Intelligence Metrics Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px' }}>
            <div className="card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-secondary)', fontSize: '12px', fontWeight: 600, marginBottom: '8px' }}>
                <ShieldAlert size={16} color={repo.overall_risk_level === 'CRITICAL' ? 'var(--risk-critical)' : 'var(--accent-sky)'} />
                <span>OVERALL REPOSITORY RISK</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px' }}>
                <span style={{ fontSize: '28px', fontWeight: 700, color: '#f8fafc' }}>
                  {repo.overall_risk_score ?? 'N/A'}<span style={{ fontSize: '16px', color: 'var(--text-muted)' }}>/100</span>
                </span>
                {repo.overall_risk_level && (
                  <span className={`risk-badge ${repo.overall_risk_level}`}>
                    {repo.overall_risk_level}
                  </span>
                )}
              </div>
            </div>

            <div className="card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-secondary)', fontSize: '12px', fontWeight: 600, marginBottom: '8px' }}>
                <AlertTriangle size={16} color="var(--risk-high)" />
                <span>CRITICAL REMEDIATIONS</span>
              </div>
              <div style={{ fontSize: '28px', fontWeight: 700, color: '#f8fafc' }}>
                {repo.critical_findings_count}
              </div>
            </div>

            <div className="card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-secondary)', fontSize: '12px', fontWeight: 600, marginBottom: '8px' }}>
                <FileCheck size={16} color="var(--accent-cyan)" />
                <span>CONTRACT INCONSISTENCIES</span>
              </div>
              <div style={{ fontSize: '28px', fontWeight: 700, color: '#f8fafc' }}>
                {repo.contract_inconsistencies_count}
              </div>
            </div>

            <div className="card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-secondary)', fontSize: '12px', fontWeight: 600, marginBottom: '8px' }}>
                <TestTube2 size={16} color="var(--risk-low)" />
                <span>TEST PROTECTION RATIO</span>
              </div>
              <div style={{ fontSize: '28px', fontWeight: 700, color: '#f8fafc' }}>
                {repo.stats?.test_protection_ratio ?? 0}%
              </div>
            </div>
          </div>

          {/* Quick Access to the 7 Features */}
          <div className="card">
            <h2 style={{ fontSize: '18px', fontWeight: 600, marginBottom: '16px', color: '#f8fafc' }}>
              The 7 Core Intelligence Capabilities
            </h2>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '14px' }}>
              {[
                { id: 'change-impact', title: '1. Change-Impact Prediction', desc: 'Predicts risk score and blast radius of modifying files.' },
                { id: 'risk-fingerprint', title: '2. Risk Fingerprint', desc: 'Multidimensional repository risk across 7 quality dimensions.' },
                { id: 'risk-evolution', title: '3. Risk Evolution & Root Causes', desc: 'Timeline trajectory correlated with churn surges and defect fixes.' },
                { id: 'ownership-risk', title: '4. Knowledge / Ownership Risk', desc: 'Evaluates module criticality and single-author dependencies.' },
                { id: 'risk-graph', title: '5. Risk Propagation Graph', desc: 'Inspects potential blast radius through dependency links.' },
                { id: 'fix-priority', title: '6. Multi-Signal Fix Priority', desc: 'Prioritizes modules requiring developer investigation.' },
                { id: 'contract-consistency', title: '7. Contract Consistency Engine', desc: 'Cross-artifact validation across Code, Docs, OpenAPI, and CI/CD.' },
              ].map((f) => (
                <div
                  key={f.id}
                  onClick={() => setCurrentTab(f.id)}
                  style={{
                    padding: '16px',
                    borderRadius: '6px',
                    border: '1px solid var(--border-color)',
                    background: '#0d131f',
                    cursor: 'pointer',
                    transition: 'border-color 0.15s ease'
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.borderColor = 'var(--accent-sky)')}
                  onMouseLeave={(e) => (e.currentTarget.style.borderColor = 'var(--border-color)')}
                >
                  <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--accent-sky)', marginBottom: '4px' }}>
                    {f.title}
                  </div>
                  <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                    {f.desc}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
