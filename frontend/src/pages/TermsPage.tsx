import React from 'react';
import { useNavigate } from 'react-router-dom';

const CONTACT_EMAIL = (import.meta.env.VITE_CONTACT_EMAIL || '').trim();

export const TermsPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="page-stack" style={{ maxWidth: '800px', margin: '0 auto' }}>
      <div>
        <button type="button" onClick={() => navigate('/')} className="btn btn-secondary" style={{ marginBottom: '16px' }}>
          &larr; Back to Dashboard
        </button>
        <h1 className="page-title" style={{ fontSize: '26px' }}>
          Terms and Conditions
        </h1>
        <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '4px' }}>
          Effective: December 2026
        </div>
      </div>

      <div className="card flex-col-md" style={{ lineHeight: 1.6, fontSize: 'var(--text-base)', color: 'var(--color-text-secondary)' }}>
        <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>1. Scope of Intelligence</h2>
        <p>
          The system provides probabilistic risk estimates, blast radius predictions, and cross-artifact contract checks derived from static analysis and available git history. These findings highlight areas for developer review and do not constitute guarantees of software correctness or security.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>2. Acceptable Use &amp; Rate Limits</h2>
        <p>
          Only submit public <code>https://github.com/owner/repo</code> repositories that you are authorized to inspect. Automated abuse, scraping, or attempts to circumvent rate limits, repository size caps, or API key controls are prohibited.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>3. Read-Only Advisory Tool</h2>
        <p>
          The analyzer operates strictly in read-only mode against cloned snapshots and never executes target repository code, opens pull requests, or modifies upstream GitHub repositories.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>4. Inquiries</h2>
        <p>
          {CONTACT_EMAIL ? (
            <>
              Questions regarding these terms may be sent to{' '}
              <a href={`mailto:${CONTACT_EMAIL}`} style={{ color: 'var(--color-accent-sky)' }}>
                {CONTACT_EMAIL}
              </a>
              .
            </>
          ) : (
            'For self-hosted deployments, configure VITE_CONTACT_EMAIL to publish a support contact address here.'
          )}
        </p>
      </div>
    </div>
  );
};

export default TermsPage;
