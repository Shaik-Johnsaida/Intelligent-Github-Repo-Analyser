import React, { useMemo, useState } from 'react';
import { ArrowUpDown, Search } from 'lucide-react';
import { EvidenceData, FixPriorityItem } from '../types';
import { RiskBadge } from '../components/RiskBadge';
import { EmptyState, ErrorState, PageSkeleton } from '../components/PageStates';

interface FixPriorityPageProps {
  items: FixPriorityItem[];
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
  onViewEvidence: (title: string, category: string, evidence: EvidenceData) => void;
}

type SortField = 'rank' | 'target_path' | 'risk_score' | 'risk_reduction_potential' | 'remediation_effort';
type SortOrder = 'asc' | 'desc';

const EFFORT_WEIGHT: Record<string, number> = { LOW: 1, MEDIUM: 2, HIGH: 3 };

export const FixPriorityPage: React.FC<FixPriorityPageProps> = ({
  items,
  isLoading,
  error,
  onRetry,
  onViewEvidence
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [priorityFilter, setPriorityFilter] = useState<string>('ALL');
  const [effortFilter, setEffortFilter] = useState<string>('ALL');
  const [sortField, setSortField] = useState<SortField>('rank');
  const [sortOrder, setSortOrder] = useState<SortOrder>('asc');

  const filteredAndSorted = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const filtered = items.filter((item) => {
      if (priorityFilter !== 'ALL' && item.priority !== priorityFilter) return false;
      const effort = item.remediation_effort || 'MEDIUM';
      if (effortFilter !== 'ALL' && effort !== effortFilter) return false;
      if (q) {
        const matchesPath = item.target_path.toLowerCase().includes(q);
        const matchesComponent = item.affected_components.some((c) => c.toLowerCase().includes(q));
        if (!matchesPath && !matchesComponent) return false;
      }
      return true;
    });

    return [...filtered].sort((a, b) => {
      let cmp = 0;
      if (sortField === 'rank') {
        cmp = a.rank - b.rank;
      } else if (sortField === 'target_path') {
        cmp = a.target_path.localeCompare(b.target_path);
      } else if (sortField === 'risk_score') {
        cmp = a.risk_score - b.risk_score;
      } else if (sortField === 'risk_reduction_potential') {
        cmp = (a.risk_reduction_potential ?? 0) - (b.risk_reduction_potential ?? 0);
      } else if (sortField === 'remediation_effort') {
        cmp = (EFFORT_WEIGHT[a.remediation_effort || 'MEDIUM'] ?? 2) - (EFFORT_WEIGHT[b.remediation_effort || 'MEDIUM'] ?? 2);
      }
      return sortOrder === 'asc' ? cmp : -cmp;
    });
  }, [items, searchQuery, priorityFilter, effortFilter, sortField, sortOrder]);

  if (isLoading) return <PageSkeleton cards={3} />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!items || items.length === 0) {
    return (
      <EmptyState
        title="No fix priority items available"
        description="Analyze a repository to generate a prioritized refactoring and remediation queue."
      />
    );
  }

  const toggleSort = (field: SortField) => {
    if (sortField === field) {
      setSortOrder((prev) => (prev === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortField(field);
      setSortOrder(field === 'rank' || field === 'target_path' ? 'asc' : 'desc');
    }
  };

  const getAriaSort = (field: SortField): 'ascending' | 'descending' | 'none' => {
    if (sortField !== field) return 'none';
    return sortOrder === 'asc' ? 'ascending' : 'descending';
  };

  return (
    <div className="page-stack">
      <div>
        <div className="page-eyebrow">Feature 6: Actionable To-Do List</div>
        <h1 className="page-title">Fix Priority Ranking</h1>
        <p className="page-subtitle">
          Search, filter, and sort the prioritized remediation table based on past bugs, complexity, dependency blast, and test coverage gaps.
        </p>
      </div>

      {/* Summary Counts */}
      <div className="card flex-row" style={{ gap: 'var(--space-6)' }}>
        <div>
          <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>CRITICAL PRIORITIES</span>
          <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, color: 'var(--color-risk-critical)' }}>
            {items.filter((i) => i.priority === 'CRITICAL').length}
          </div>
        </div>
        <div>
          <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>HIGH PRIORITIES</span>
          <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, color: 'var(--color-risk-high)' }}>
            {items.filter((i) => i.priority === 'HIGH').length}
          </div>
        </div>
        <div>
          <span style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>AVERAGE RISK REDUCTION</span>
          <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, color: 'var(--color-accent-sky)' }}>
            ~{Math.round(items.reduce((acc, i) => acc + (i.risk_reduction_potential ?? 0), 0) / Math.max(items.length, 1))} pts
          </div>
        </div>
      </div>

      {/* Search & Filter Toolbar */}
      <div className="card filter-toolbar" role="region" aria-label="Filter and search fix priorities">
        <div style={{ flex: 1, minWidth: '220px', position: 'relative', display: 'flex', alignItems: 'center' }}>
          <Search size={15} color="var(--color-text-muted)" aria-hidden="true" style={{ position: 'absolute', left: '12px' }} />
          <label htmlFor="fix-priority-search" className="sr-only">
            Search file path or component
          </label>
          <input
            id="fix-priority-search"
            type="search"
            placeholder="Search file path or subsystem..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="input-control"
            style={{ width: '100%', paddingLeft: '36px' }}
          />
        </div>

        <label htmlFor="priority-filter" className="sr-only">Filter by priority</label>
        <select
          id="priority-filter"
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="select-control"
          aria-label="Filter by priority level"
        >
          <option value="ALL">All Priorities</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>

        <label htmlFor="effort-filter" className="sr-only">Filter by effort</label>
        <select
          id="effort-filter"
          value={effortFilter}
          onChange={(e) => setEffortFilter(e.target.value)}
          className="select-control"
          aria-label="Filter by remediation effort"
        >
          <option value="ALL">All Efforts</option>
          <option value="LOW">Low Effort</option>
          <option value="MEDIUM">Medium Effort</option>
          <option value="HIGH">High Effort</option>
        </select>
      </div>

      {/* Sortable & Filterable Fix-Priority Table */}
      <div className="card">
        <div className="flex-between" style={{ marginBottom: '12px' }}>
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 600 }}>
            Prioritized Components ({filteredAndSorted.length} of {items.length})
          </h2>
        </div>
        <div className="table-responsive">
          <table className="responsive-stack">
            <thead>
              <tr>
                <th aria-sort={getAriaSort('rank')}>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('rank')}>
                    <span>Rank</span>
                    <ArrowUpDown size={13} aria-hidden="true" />
                  </button>
                </th>
                <th aria-sort={getAriaSort('target_path')}>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('target_path')}>
                    <span>Component &amp; Diagnosis</span>
                    <ArrowUpDown size={13} aria-hidden="true" />
                  </button>
                </th>
                <th>Priority</th>
                <th aria-sort={getAriaSort('risk_score')}>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('risk_score')}>
                    <span>Risk Score</span>
                    <ArrowUpDown size={13} aria-hidden="true" />
                  </button>
                </th>
                <th aria-sort={getAriaSort('risk_reduction_potential')}>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('risk_reduction_potential')}>
                    <span>Est. Reduction</span>
                    <ArrowUpDown size={13} aria-hidden="true" />
                  </button>
                </th>
                <th aria-sort={getAriaSort('remediation_effort')}>
                  <button type="button" className="sort-btn" onClick={() => toggleSort('remediation_effort')}>
                    <span>Effort</span>
                    <ArrowUpDown size={13} aria-hidden="true" />
                  </button>
                </th>
                <th>Evidence</th>
              </tr>
            </thead>
            <tbody>
              {filteredAndSorted.map((item) => (
                <tr key={item.rank}>
                  <td data-label="Rank">
                    <span className="inline-code-pill" style={{ fontWeight: 700 }}>
                      #{item.rank}
                    </span>
                  </td>
                  <td data-label="Component" style={{ minWidth: '240px' }}>
                    <code style={{ fontWeight: 600, color: 'var(--color-text-primary)', wordBreak: 'break-all' }}>
                      {item.target_path}
                    </code>
                    <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
                      {item.recommended_investigation}
                    </div>
                    <div className="flex-row" style={{ marginTop: '6px', fontSize: 'var(--text-xs)', color: 'var(--color-text-muted)' }}>
                      <span>Defects: <strong>{item.contributing_signals.defect_risk ?? 0}</strong></span>
                      <span>Debt: <strong>{item.contributing_signals.technical_debt ?? 0}</strong></span>
                      <span>Churn: <strong>{item.contributing_signals.change_frequency ?? 0}</strong></span>
                      <span>Blast: <strong>{item.contributing_signals.dependency_impact ?? 0}</strong></span>
                    </div>
                  </td>
                  <td data-label="Priority">
                    <RiskBadge level={item.priority} />
                  </td>
                  <td data-label="Risk Score">
                    <strong>{item.risk_score}</strong>/100
                    {item.post_remediation_score !== undefined && (
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-accent-sky)' }}>
                        Target: {item.post_remediation_score}/100
                      </div>
                    )}
                  </td>
                  <td data-label="Est. Reduction">
                    {item.risk_reduction_potential !== undefined ? (
                      <span style={{ color: 'var(--color-risk-low)', fontWeight: 600 }}>
                        -{item.risk_reduction_potential} pts
                      </span>
                    ) : (
                      'N/A'
                    )}
                  </td>
                  <td data-label="Effort">
                    <RiskBadge level="NEUTRAL" label={item.remediation_effort || 'MEDIUM'} />
                  </td>
                  <td data-label="Evidence">
                    <button
                      type="button"
                      onClick={() =>
                        onViewEvidence(
                          `Priority #${item.rank}: ${item.target_path}`,
                          'Remediation Evidence Signals',
                          {
                            metrics: item.evidence,
                            contributing_signals: item.contributing_signals,
                            ranking_rationale: item.ranking_rationale,
                          }
                        )
                      }
                      className="btn btn-secondary btn-xs"
                    >
                      View Evidence
                    </button>
                  </td>
                </tr>
              ))}
              {filteredAndSorted.length === 0 && (
                <tr>
                  <td colSpan={7} style={{ textAlign: 'center', color: 'var(--color-text-muted)' }}>
                    No fix-priority items match the current search or filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default FixPriorityPage;
