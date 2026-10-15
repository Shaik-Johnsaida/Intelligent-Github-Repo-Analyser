import React from 'react';

interface TermsPageProps {
  onBack: () => void;
}

export const TermsPage: React.FC<TermsPageProps> = ({ onBack }) => {
  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div>
        <button onClick={onBack} className="btn btn-secondary" style={{ marginBottom: '16px' }}>
          &larr; Back to Dashboard
        </button>
        <h1 style={{ fontSize: '26px', fontWeight: 700, color: '#f8fafc' }}>
          Terms and Conditions
        </h1>
        <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
          Effective: October 2026
        </div>
      </div>

      <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '16px', lineHeight: 1.6, fontSize: '14px', color: 'var(--text-secondary)' }}>
        <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>1. Scope of Intelligence</h2>
        <p>
          The system provides probabilistic risk estimates, blast radius predictions, and cross-artifact contract checks. These findings recommend areas for developer investigation and do not constitute absolute guarantees of software correctness.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>2. Acceptable Use</h2>
        <p>
          Users must only submit repository URLs for which they have authorization or which are publicly available under open-source licenses. Automated denial of service or abuse of mining endpoints is prohibited.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>3. Disclaimer of Production Modification</h2>
        <p>
          The system is purely analytical and advisory. It will never automatically modify production repositories, delete branches, or deploy unverified code patches.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>4. Inquiries</h2>
        <p>
          Questions regarding terms may be directed to <a href="mailto:legal@repo-intel.local" style={{ color: 'var(--accent-sky)' }}>legal@repo-intel.local</a>.
        </p>
      </div>
    </div>
  );
};
