import React from 'react';
import { Shield, GitBranch, Terminal, Layers, FileDown, RefreshCw } from 'lucide-react';
import { RepositoryDetail } from '../types';

interface NavbarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
  activeRepo: RepositoryDetail | null;
  onRefresh: () => void;
  onDownloadReport: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentTab,
  setCurrentTab,
  activeRepo,
  onRefresh,
  onDownloadReport,
}) => {
  return (
    <header style={{
      borderBottom: '1px solid var(--border-color)',
      backgroundColor: '#0d131f',
      position: 'sticky',
      top: 0,
      zIndex: 100,
    }}>
      <div style={{
        maxWidth: '1440px',
        margin: '0 auto',
        padding: '12px 24px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '12px'
      }}>
        {/* Clickable Logo (Strict Rule 30) */}
        <div
          onClick={() => setCurrentTab('overview')}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            cursor: 'pointer',
            userSelect: 'none'
          }}
          title="Return to Overview"
        >
          <div style={{
            background: 'rgba(2, 132, 199, 0.15)',
            border: '1px solid rgba(2, 132, 199, 0.4)',
            borderRadius: '6px',
            padding: '6px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'var(--accent-sky)'
          }}>
            <Shield size={20} />
          </div>
          <div>
            <div style={{ fontSize: '15px', fontWeight: 700, color: '#f8fafc', letterSpacing: '-0.2px' }}>
              REPO INTEL
            </div>
            <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
              Multi-Signal Evidence Fusion
            </div>
          </div>
        </div>

        {/* Current Active Repo Badge */}
        {activeRepo && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '6px 12px',
            background: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            borderRadius: '6px',
            fontSize: '13px'
          }}>
            <GitBranch size={14} color="var(--accent-sky)" />
            <span style={{ fontWeight: 600 }}>{activeRepo.owner}/{activeRepo.name}</span>
            <span style={{ color: 'var(--text-muted)' }}>({activeRepo.default_branch})</span>
            <button
              onClick={onRefresh}
              className="btn btn-secondary"
              style={{ padding: '3px 8px', fontSize: '11px' }}
              title="Refresh analysis"
            >
              <RefreshCw size={12} />
            </button>
          </div>
        )}

        {/* Action Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {activeRepo && activeRepo.status === 'completed' && (
            <button
              onClick={onDownloadReport}
              className="btn btn-outline"
              title="Export Repository Intelligence Report"
            >
              <FileDown size={14} />
              <span>Download Report</span>
            </button>
          )}

          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-secondary"
            title="OpenAPI / Swagger Documentation"
          >
            <Terminal size={14} />
            <span>API Docs</span>
          </a>
        </div>
      </div>
    </header>
  );
};
