export const ROUTE_TITLES: Record<string, string> = {
  overview: 'Dashboard | Repository Intelligence',
  compare: 'Compare Snapshots | Repository Intelligence',
  'change-impact': 'Change Impact Prediction | Repository Intelligence',
  'risk-fingerprint': 'Risk Fingerprint | Repository Intelligence',
  'risk-evolution': 'Risk Evolution & Root Causes | Repository Intelligence',
  'ownership-risk': 'Knowledge Concentration & Ownership | Repository Intelligence',
  'risk-graph': 'Risk Propagation Graph | Repository Intelligence',
  'fix-priority': 'Multi-Signal Fix Priority | Repository Intelligence',
  'contract-consistency': 'Contract Consistency Engine | Repository Intelligence',
  evaluation: 'Model Evaluation & Ablation | Repository Intelligence',
  privacy: 'Privacy Policy | Repository Intelligence',
  terms: 'Terms & Conditions | Repository Intelligence',
};

export const ROUTE_DESCRIPTIONS: Record<string, string> = {
  overview: 'Inspect code health, test coverage, and risks in any public GitHub repository.',
  compare: 'Compare two analysis snapshots to see whether repository risk increased or decreased.',
  'change-impact': 'Predict which files could break before you make changes.',
  'risk-fingerprint': 'Evaluate overall repository safety across 7 key code health areas.',
  'risk-evolution': 'Track how code risk changed across past commits.',
  'ownership-risk': 'Inspect module knowledge concentration without exposing personal emails.',
  'risk-graph': 'Visualize how files connect and where bugs can spread.',
  'fix-priority': 'Filter and sort an ordered to-do list of high-risk files to fix first.',
  'contract-consistency': 'Check that code, docs, and configs match.',
  evaluation: 'Review accuracy scores and benchmarks for the prediction models.',
  privacy: 'Privacy policy, contributor anonymization, and data retention guarantees.',
  terms: 'Terms of service and analytical advisory scope.',
};

export function resolveCurrentTab(pathname: string): { routeRepoId?: number; currentTab: string } {
  const parts = pathname.split('/').filter(Boolean);
  const routeRepoId = parts[0] === 'repo' && parts[1] ? Number(parts[1]) : undefined;
  if (parts[0] === 'repo') {
    return { routeRepoId, currentTab: parts[2] || 'overview' };
  }
  if (parts[0] === 'privacy' || parts[0] === 'terms') {
    return { routeRepoId, currentTab: parts[0] };
  }
  return { routeRepoId, currentTab: parts.length === 0 ? 'overview' : 'not-found' };
}
