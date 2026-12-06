import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Shield, GitBranch, FileDown, RefreshCw, Trash2, Sun, Moon, GitCompareArrows } from 'lucide-react';
import { RepositoryDetail } from '../types';

interface NavbarProps {
  activeRepo: RepositoryDetail | null;
  onRefresh: () => void;
  onDownloadReport: () => void;
  onDeleteRepo: () => void;
  isDeleting?: boolean;
  theme: 'dark' | 'light';
  onToggleTheme: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeRepo,
  onRefresh,
  onDownloadReport,
  onDeleteRepo,
  isDeleting = false,
  theme,
  onToggleTheme,
}) => {
  const navigate = useNavigate();

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <button
          type="button"
          className="navbar-brand"
          onClick={() => navigate('/')}
          aria-label="Return to Home"
        >
          <span className="navbar-logo-icon" aria-hidden="true">
            <Shield size={20} />
          </span>
          <span>
            <span className="navbar-brand-title">REPO INTEL</span>
            <span className="navbar-brand-subtitle">GitHub Code &amp; Risk Analyzer</span>
          </span>
        </button>

        {activeRepo && (
          <div className="navbar-repo-pill" aria-label="Active repository">
            <GitBranch size={14} color="var(--color-accent-sky)" aria-hidden="true" />
            <span className="navbar-repo-name">
              {activeRepo.owner}/{activeRepo.name}
            </span>
            <span className="navbar-repo-branch">({activeRepo.default_branch})</span>
            {activeRepo.latest_commit_sha && (
              <code className="inline-code-pill" title={`HEAD ${activeRepo.latest_commit_sha}`}>
                {activeRepo.latest_commit_sha.slice(0, 7)}
              </code>
            )}
            <button
              type="button"
              onClick={onRefresh}
              className="btn btn-secondary btn-xs"
              aria-label="Refresh repository analysis"
              title="Refresh data"
            >
              <RefreshCw size={12} aria-hidden="true" />
            </button>
          </div>
        )}

        <div className="navbar-actions">
          <button
            type="button"
            onClick={onToggleTheme}
            className="btn btn-secondary btn-sm"
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            title={theme === 'dark' ? 'Light mode' : 'Dark mode'}
          >
            {theme === 'dark' ? <Sun size={14} aria-hidden="true" /> : <Moon size={14} aria-hidden="true" />}
            <span>{theme === 'dark' ? 'Light' : 'Dark'}</span>
          </button>

          {activeRepo && activeRepo.snapshot_count >= 2 && (
            <button
              type="button"
              onClick={() => navigate(`/repo/${activeRepo.id}/compare`)}
              className="btn btn-primary btn-sm"
              aria-label="Compare snapshots"
            >
              <GitCompareArrows size={14} aria-hidden="true" />
              <span>Compare</span>
            </button>
          )}

          {activeRepo && activeRepo.status === 'completed' && (
            <button
              type="button"
              onClick={onDownloadReport}
              className="btn btn-outline btn-sm"
              aria-label="Download full analysis report"
            >
              <FileDown size={14} aria-hidden="true" />
              <span>Report</span>
            </button>
          )}

          {activeRepo && activeRepo.status !== 'analyzing' && (
            <button
              type="button"
              onClick={onDeleteRepo}
              disabled={isDeleting}
              className="btn btn-danger btn-sm"
              aria-label="Delete stored analysis data"
              title="Delete stored analysis and cloned files"
            >
              <Trash2 size={14} aria-hidden="true" />
              <span>{isDeleting ? 'Deleting...' : 'Delete'}</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
};
