import React from 'react';
import { Mail, FileText, Shield, ExternalLink } from 'lucide-react';

interface FooterProps {
  setCurrentTab: (tab: string) => void;
}

export const Footer: React.FC<FooterProps> = ({ setCurrentTab }) => {
  return (
    <footer style={{
      borderTop: '1px solid var(--border-color)',
      backgroundColor: '#090d14',
      padding: '32px 24px 40px',
      marginTop: 'auto',
      fontSize: '13px',
      color: 'var(--text-secondary)'
    }}>
      <div style={{
        maxWidth: '1440px',
        margin: '0 auto',
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: 'space-between',
        alignItems: 'center',
        gap: '20px'
      }}>
        {/* Left: Branding & Research Identity */}
        <div>
          <div style={{ fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
            Repository-Level Intelligence Through Multi-Signal Evidence Fusion
          </div>
          <div style={{ color: 'var(--text-muted)', fontSize: '12px' }}>
            Empirical software-mining & multidimensional risk profiling across code, history, and contracts.
          </div>
        </div>

        {/* Center: Legal & System Navigation Links (Strict Rules 12, 13, 20) */}
        <div style={{ display: 'flex', gap: '20px', alignItems: 'center' }}>
          <button
            onClick={() => setCurrentTab('privacy')}
            style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '13px', textDecoration: 'underline' }}
          >
            Privacy Policy
          </button>
          <button
            onClick={() => setCurrentTab('terms')}
            style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '13px', textDecoration: 'underline' }}
          >
            Terms and Conditions
          </button>
          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            style={{ color: 'var(--text-secondary)', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '4px' }}
          >
            API Specification <ExternalLink size={12} />
          </a>
        </div>

        {/* Right: Clickable Support Mail & Copyright 2026 (Strict Rules 22, 31) */}
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '4px' }}>
          <a
            href="mailto:research@repo-intel.local"
            style={{
              color: 'var(--accent-sky)',
              textDecoration: 'none',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Mail size={13} />
            research@repo-intel.local
          </a>
          <div style={{ color: 'var(--text-muted)', fontSize: '12px' }}>
            &copy; 2026 Intelligent GitHub Repository Analyzer. All rights reserved.
          </div>
        </div>
      </div>
    </footer>
  );
};
