import assert from 'node:assert/strict';
import test from 'node:test';
import { filterAndSortFixPriorities } from '../src/utils/fixPriorityUtils.ts';
import { resolveCurrentTab } from '../src/config/routes.ts';

const SAMPLE_ITEMS = [
  {
    rank: 1,
    target_path: 'backend/app/api/features.py',
    priority: 'CRITICAL' as const,
    risk_score: 78,
    risk_reduction_potential: 58.5,
    remediation_effort: 'HIGH' as const,
    contributing_signals: { defect_risk: 20 },
    affected_components: ['backend/app/api'],
    recommended_investigation: 'Split handlers',
  },
  {
    rank: 2,
    target_path: 'frontend/src/pages/FixPriorityPage.tsx',
    priority: 'HIGH' as const,
    risk_score: 54.2,
    risk_reduction_potential: 32.5,
    remediation_effort: 'MEDIUM' as const,
    contributing_signals: { defect_risk: 10 },
    affected_components: ['frontend/src/pages'],
    recommended_investigation: 'Add filters test',
  },
];

test('filterAndSortFixPriorities filters by query, priority, and effort', () => {
  const onlyHigh = filterAndSortFixPriorities(SAMPLE_ITEMS, '', 'HIGH', 'ALL', 'rank', 'asc');
  assert.equal(onlyHigh.length, 1);
  assert.equal(onlyHigh[0].target_path, 'frontend/src/pages/FixPriorityPage.tsx');

  const search = filterAndSortFixPriorities(SAMPLE_ITEMS, 'features', 'ALL', 'ALL', 'rank', 'asc');
  assert.equal(search.length, 1);
  assert.equal(search[0].rank, 1);

  const byScoreAsc = filterAndSortFixPriorities(SAMPLE_ITEMS, '', 'ALL', 'ALL', 'risk_score', 'asc');
  assert.equal(byScoreAsc[0].risk_score, 54.2);
});

test('resolveCurrentTab resolves workspace, privacy, and root routes accurately', () => {
  assert.deepEqual(resolveCurrentTab('/'), { routeRepoId: undefined, currentTab: 'overview' });
  assert.deepEqual(resolveCurrentTab('/repo/15/fix-priority'), { routeRepoId: 15, currentTab: 'fix-priority' });
  assert.deepEqual(resolveCurrentTab('/privacy'), { routeRepoId: undefined, currentTab: 'privacy' });
  assert.deepEqual(resolveCurrentTab('/unknown/path'), { routeRepoId: undefined, currentTab: 'not-found' });
});
