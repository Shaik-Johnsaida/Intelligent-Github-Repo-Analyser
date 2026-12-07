import type { FixPriorityItem } from '../types/index.ts';

export type SortField =
  | 'rank'
  | 'target_path'
  | 'risk_score'
  | 'risk_reduction_potential'
  | 'remediation_effort';
export type SortOrder = 'asc' | 'desc';

const EFFORT_WEIGHT: Record<string, number> = { LOW: 1, MEDIUM: 2, HIGH: 3 };

function compareItems(a: FixPriorityItem, b: FixPriorityItem, field: SortField): number {
  switch (field) {
    case 'rank':
      return a.rank - b.rank;
    case 'target_path':
      return a.target_path.localeCompare(b.target_path);
    case 'risk_score':
      return a.risk_score - b.risk_score;
    case 'risk_reduction_potential':
      return (a.risk_reduction_potential ?? 0) - (b.risk_reduction_potential ?? 0);
    case 'remediation_effort':
      return (
        (EFFORT_WEIGHT[a.remediation_effort || 'MEDIUM'] ?? 2) -
        (EFFORT_WEIGHT[b.remediation_effort || 'MEDIUM'] ?? 2)
      );
  }
}

export function filterAndSortFixPriorities(
  items: FixPriorityItem[],
  searchQuery: string,
  priorityFilter: string,
  effortFilter: string,
  sortField: SortField,
  sortOrder: SortOrder
): FixPriorityItem[] {
  const q = searchQuery.trim().toLowerCase();
  const filtered = items.filter((item) => {
    if (priorityFilter !== 'ALL' && item.priority !== priorityFilter) return false;
    if (effortFilter !== 'ALL' && (item.remediation_effort || 'MEDIUM') !== effortFilter) return false;
    if (!q) return true;
    return (
      item.target_path.toLowerCase().includes(q) ||
      item.affected_components.some((c) => c.toLowerCase().includes(q))
    );
  });

  return [...filtered].sort((a, b) => {
    const cmp = compareItems(a, b, sortField);
    return sortOrder === 'asc' ? cmp : -cmp;
  });
}
