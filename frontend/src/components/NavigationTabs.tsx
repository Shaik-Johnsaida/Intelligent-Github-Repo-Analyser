import React from 'react';
import {
  LayoutDashboard,
  Zap,
  Fingerprint,
  TrendingUp,
  Users,
  Network,
  ListOrdered,
  FileCheck,
  Scale
} from 'lucide-react';

interface NavigationTabsProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
  contractCount?: number;
  criticalCount?: number;
}

export const NavigationTabs: React.FC<NavigationTabsProps> = ({
  currentTab,
  setCurrentTab,
  contractCount = 0,
  criticalCount = 0,
}) => {
  const tabs = [
    { id: 'overview', label: 'Overview', icon: LayoutDashboard },
    { id: 'change-impact', label: '1. Change Impact', icon: Zap },
    { id: 'risk-fingerprint', label: '2. Risk Fingerprint', icon: Fingerprint },
    { id: 'risk-evolution', label: '3. Risk Evolution', icon: TrendingUp },
    { id: 'ownership-risk', label: '4. Knowledge / Ownership', icon: Users },
    { id: 'risk-graph', label: '5. Risk Propagation', icon: Network },
    { id: 'fix-priority', label: '6. Fix Priority', icon: ListOrdered, badge: criticalCount > 0 ? criticalCount : undefined },
    { id: 'contract-consistency', label: '7. Contract Consistency', icon: FileCheck, badge: contractCount > 0 ? contractCount : undefined },
    { id: 'evaluation', label: 'Evaluation & Ablation', icon: Scale },
  ];

  return (
    <nav style={{
      borderBottom: '1px solid var(--border-color)',
      backgroundColor: 'var(--bg-main)',
      overflowX: 'auto',
      whiteSpace: 'nowrap'
    }}>
      <div style={{
        maxWidth: '1440px',
        margin: '0 auto',
        padding: '0 24px',
        display: 'flex',
        gap: '4px'
      }}>
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = currentTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setCurrentTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '12px 14px',
                fontSize: '13px',
                fontWeight: isActive ? 600 : 500,
                color: isActive ? 'var(--accent-sky)' : 'var(--text-secondary)',
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid var(--accent-sky)' : '2px solid transparent',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
                borderRadius: '0'
              }}
            >
              <Icon size={15} />
              <span>{tab.label}</span>
              {tab.badge !== undefined && (
                <span style={{
                  padding: '1px 6px',
                  borderRadius: '4px',
                  fontSize: '10px',
                  fontWeight: 700,
                  background: 'rgba(244, 63, 94, 0.2)',
                  color: '#fb7185',
                  border: '1px solid rgba(244, 63, 94, 0.3)'
                }}>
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
