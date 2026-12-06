import React, { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Zap,
  Fingerprint,
  TrendingUp,
  Users,
  Network,
  ListOrdered,
  FileCheck,
  Scale,
  GitCompareArrows,
  Menu,
  X
} from 'lucide-react';

export interface TabDefinition {
  id: string;
  label: string;
  icon: React.FC<{ size?: number; 'aria-hidden'?: boolean }>;
  badge?: number;
}

interface NavigationTabsProps {
  currentTab: string;
  repoId?: number;
  contractCount?: number;
  criticalCount?: number;
  snapshotCount?: number;
}

export const NavigationTabs: React.FC<NavigationTabsProps> = ({
  currentTab,
  repoId,
  contractCount = 0,
  criticalCount = 0,
  snapshotCount = 0,
}) => {
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const tabs: TabDefinition[] = [
    { id: 'overview', label: 'Overview', icon: LayoutDashboard },
    {
      id: 'compare',
      label: 'Compare',
      icon: GitCompareArrows,
      badge: snapshotCount >= 2 ? snapshotCount : undefined,
    },
    { id: 'change-impact', label: '1. Change Impact', icon: Zap },
    { id: 'risk-fingerprint', label: '2. Risk Fingerprint', icon: Fingerprint },
    { id: 'risk-evolution', label: '3. Risk Evolution', icon: TrendingUp },
    { id: 'ownership-risk', label: '4. Knowledge / Ownership', icon: Users },
    { id: 'risk-graph', label: '5. Risk Propagation', icon: Network },
    {
      id: 'fix-priority',
      label: '6. Fix Priority',
      icon: ListOrdered,
      badge: criticalCount > 0 ? criticalCount : undefined,
    },
    {
      id: 'contract-consistency',
      label: '7. Contract Consistency',
      icon: FileCheck,
      badge: contractCount > 0 ? contractCount : undefined,
    },
    { id: 'evaluation', label: 'Evaluation', icon: Scale },
  ];

  const activeLabel = tabs.find((t) => t.id === currentTab)?.label || 'Navigation';

  const handleSelectTab = (tabId: string) => {
    setMobileOpen(false);
    if (tabId === 'overview' && !repoId) {
      navigate('/');
      return;
    }
    if (repoId) {
      navigate(`/repo/${repoId}/${tabId}`);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>, index: number) => {
    let nextIndex: number | null = null;
    if (e.key === 'ArrowRight') {
      nextIndex = (index + 1) % tabs.length;
    } else if (e.key === 'ArrowLeft') {
      nextIndex = (index - 1 + tabs.length) % tabs.length;
    } else if (e.key === 'Home') {
      nextIndex = 0;
    } else if (e.key === 'End') {
      nextIndex = tabs.length - 1;
    }

    if (nextIndex !== null) {
      e.preventDefault();
      tabRefs.current[nextIndex]?.focus();
    }
  };

  return (
    <nav className="nav-tabs-bar" aria-label="Analysis views">
      <div className="nav-tabs-mobile-header">
        <span className="nav-tabs-mobile-current">{activeLabel}</span>
        <button
          type="button"
          className="btn btn-secondary btn-xs"
          aria-expanded={mobileOpen}
          aria-controls="analysis-tablist"
          aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
          onClick={() => setMobileOpen((prev) => !prev)}
        >
          {mobileOpen ? <X size={16} aria-hidden={true} /> : <Menu size={16} aria-hidden={true} />}
          <span>Views</span>
        </button>
      </div>

      <div
        id="analysis-tablist"
        role="tablist"
        aria-label="Repository intelligence features"
        className={`nav-tabs-scroll ${mobileOpen ? 'is-open' : ''}`}
      >
        {tabs.map((tab, idx) => {
          const Icon = tab.icon;
          const isActive = currentTab === tab.id;
          const isDisabled = !repoId && tab.id !== 'overview';
          return (
            <button
              key={tab.id}
              ref={(el) => {
                tabRefs.current[idx] = el;
              }}
              type="button"
              role="tab"
              aria-selected={isActive}
              aria-disabled={isDisabled}
              disabled={isDisabled}
              title={isDisabled ? 'Analyze a GitHub repository first' : tab.label}
              onClick={() => handleSelectTab(tab.id)}
              onKeyDown={(e) => handleKeyDown(e, idx)}
              className={`nav-tab ${isActive ? 'is-active' : ''}`}
            >
              <Icon size={15} aria-hidden={true} />
              <span>{tab.label}</span>
              {tab.badge !== undefined && (
                <span className="nav-tab-badge" aria-label={`${tab.badge} items`}>
                  {tab.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>
    </nav>
  );
};
