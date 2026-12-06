import React from 'react';
import { useNavigate } from 'react-router-dom';

const CONTACT_EMAIL = (import.meta.env.VITE_CONTACT_EMAIL || '').trim();

export const PrivacyPolicy: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="page-stack" style={{ maxWidth: '800px', margin: '0 auto' }}>
      <div>
        <button type="button" onClick={() => navigate('/')} className="btn btn-secondary" style={{ marginBottom: '16px' }}>
          &larr; Back to Home
        </button>
        <h1 className="page-title" style={{ fontSize: '26px' }}>
          Privacy Policy
        </h1>
        <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '4px' }}>
          Last updated: December 2026
        </div>
      </div>

      <div className="card flex-col-md" style={{ lineHeight: 1.6, fontSize: 'var(--text-base)', color: 'var(--color-text-secondary)' }}>
        <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>1. Information We Process</h2>
        <p>
          The Intelligent GitHub Repository Analyzer accepts only canonical public GitHub URLs (<code>https://github.com/owner/repo</code>). It shallow-clones public repositories (up to 500 recent commits by default) to inspect source code structure, commit history, and documentation contracts. Local filesystem paths are never accepted.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>2. Contributor Privacy &amp; Non-Judgment</h2>
        <p>
          Ownership and knowledge-concentration views evaluate module bus-factor distribution across the codebase. Contributor email addresses are never returned by ownership or comparison APIs and are never stored in analysis snapshots—only display names and short non-reversible SHA-256 hashes are used.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>3. Data Storage, Snapshots &amp; Deletion</h2>
        <p>
          Analysis metrics and up to 20 historical snapshots per repository are stored in the configured SQLite or PostgreSQL database, and cloned workspaces are kept inside an isolated server directory with strict size, file-count, symlink, and timeout limits. Stored records follow the server&apos;s retention window (<code>DATA_RETENTION_DAYS</code>, default 30 days), and you can purge any repository&apos;s stored data, snapshots, and cloned folder immediately using the <strong>Delete</strong> button or <code>DELETE /api/repositories/&#123;id&#125;</code>.
        </p>

        <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>4. Contact</h2>
        <p>
          {CONTACT_EMAIL ? (
            <>
              Questions regarding privacy or data retention can be directed to{' '}
              <a href={`mailto:${CONTACT_EMAIL}`} style={{ color: 'var(--color-accent-sky)' }}>
                {CONTACT_EMAIL}
              </a>
              .
            </>
          ) : (
            'For self-hosted deployments, set VITE_CONTACT_EMAIL at build time to publish an administrator contact address here.'
          )}
        </p>
      </div>
    </div>
  );
};

export default PrivacyPolicy;
