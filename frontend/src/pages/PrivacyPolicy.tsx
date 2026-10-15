import React from 'react';
import { Shield } from 'lucide-react';

interface PrivacyPolicyProps {
  onBack: () => void;
}

export const PrivacyPolicy: React.FC<PrivacyPolicyProps> = ({ onBack }) => {
  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div>
        <button onClick={onBack} className="btn btn-secondary" style={{ marginBottom: '16px' }}>
          &larr; Back to Dashboard
        </button>
        <h1 style={{ fontSize: '26px', fontWeight: 700, color: '#f8fafc' }}>
          Privacy Policy
        </h1>
        <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
          Last updated: October 2026
        </div>
      </div>

      <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '16px', lineHeight: 1.6, fontSize: '14px', color: 'var(--text-secondary)' }}>
        <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>1. Information We Process</h2>
        <p>
          The Intelligent GitHub Repository Analyzer processes public git repositories, source code files, commit metadata, and public developer contribution histories solely to compute repository-level risk scores.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>2. Objective Analysis &amp; Non-Judgment Guarantee</h2>
        <p>
          Our socio-technical and ownership analysis evaluates repository knowledge distribution and redundancy. We do not evaluate personal developer performance, grade individuals, or track personal browsing habits.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>3. Data Storage &amp; Isolation</h2>
        <p>
          Cloned repository files and AST representations are stored in local isolated workspaces. We do not execute arbitrary source code or transmit proprietary codebase tokens to third-party public AI providers.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>4. Contact Information</h2>
        <p>
          If you have inquiries regarding privacy or repository processing, reach us at <a href="mailto:privacy@repo-intel.local" style={{ color: 'var(--accent-sky)' }}>privacy@repo-intel.local</a>.
        </p>
      </div>
    </div>
  );
};
