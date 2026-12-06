import React from 'react';
import { Link } from 'react-router-dom';
import { Mail } from 'lucide-react';

const CURRENT_YEAR = new Date().getFullYear();
const CONTACT_EMAIL = (import.meta.env.VITE_CONTACT_EMAIL || '').trim();

export const Footer: React.FC = () => {
  return (
    <footer className="app-footer">
      <div className="app-footer-inner">
        <div>
          <div style={{ fontWeight: 600, color: 'var(--color-text-primary)', marginBottom: '4px' }}>
            Intelligent GitHub Repository Analyzer
          </div>
          <div style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>
            Simple, clear insights into code health, change impact, and team ownership.
          </div>
        </div>

        <nav className="footer-links" aria-label="Legal and policy links">
          <Link to="/privacy" className="footer-link">
            Privacy Policy
          </Link>
          <Link to="/terms" className="footer-link">
            Terms and Conditions
          </Link>
        </nav>

        <div className="flex-col-sm" style={{ alignItems: 'flex-start' }}>
          {CONTACT_EMAIL && (
            <a
              href={`mailto:${CONTACT_EMAIL}`}
              className="flex-row"
              style={{ color: 'var(--color-accent-sky)', textDecoration: 'none' }}
            >
              <Mail size={13} aria-hidden="true" />
              <span>{CONTACT_EMAIL}</span>
            </a>
          )}
          <div style={{ color: 'var(--color-text-muted)', fontSize: 'var(--text-sm)' }}>
            &copy; {CURRENT_YEAR} Intelligent GitHub Repository Analyzer. All rights reserved.
          </div>
        </div>
      </div>
    </footer>
  );
};
