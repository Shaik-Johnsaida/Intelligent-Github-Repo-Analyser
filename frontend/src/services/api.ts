import {
  RepositorySummary,
  RepositoryDetail,
  RiskFingerprint,
  ChangeImpactPrediction,
  RiskTimelineResponse,
  OwnershipResponse,
  PropagationGraphResponse,
  FixPriorityItem,
  ContractConsistencyResponse,
  EvaluationResponse,
  RepositoryHistoryResponse,
  ComparisonResponse
} from '../types';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/+$/, '');
const API_KEY = import.meta.env.VITE_API_KEY || '';

function buildHeaders(includeJson = false): HeadersInit {
  const headers: Record<string, string> = {};
  if (includeJson) headers['Content-Type'] = 'application/json';
  if (API_KEY) headers['X-API-Key'] = API_KEY;
  return headers;
}

async function parseError(res: Response, fallback: string): Promise<string> {
  try {
    const data = (await res.json()) as { detail?: string; error?: string };
    return data.detail || data.error || `${fallback} (HTTP ${res.status})`;
  } catch {
    return `${fallback} (HTTP ${res.status})`;
  }
}

async function requestJson<T>(path: string, fallback: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { ...buildHeaders(Boolean(init?.body)), ...(init?.headers as Record<string, string> | undefined) },
  });
  if (!res.ok) throw new Error(await parseError(res, fallback));
  return res.json() as Promise<T>;
}

export const api = {
  listRepositories: () =>
    requestJson<RepositorySummary[]>('/repositories', 'Failed to load repositories'),

  analyzeRepository: (url: string, force = false) =>
    requestJson<RepositorySummary>('/repositories/analyze', 'Failed to submit repository for analysis', {
      method: 'POST',
      body: JSON.stringify({ url, force }),
    }),

  deleteRepository: (id: number) =>
    requestJson<{ status: string; repository_id: number }>(`/repositories/${id}`, 'Failed to delete repository analysis', {
      method: 'DELETE',
    }),

  getRepository: (id: number) =>
    requestJson<RepositoryDetail>(`/repositories/${id}`, 'Failed to load repository details'),

  getRepositoryHistory: (id: number) =>
    requestJson<RepositoryHistoryResponse>(`/repositories/${id}/history`, 'Failed to load snapshot history'),

  compareSnapshots: (id: number, fromId?: number, toId?: number) => {
    const params = new URLSearchParams();
    if (fromId !== undefined) params.set('from', String(fromId));
    if (toId !== undefined) params.set('to', String(toId));
    const qs = params.toString() ? `?${params.toString()}` : '';
    return requestJson<ComparisonResponse>(`/repositories/${id}/compare${qs}`, 'Failed to compare repository snapshots');
  },

  getRiskFingerprint: (id: number) =>
    requestJson<RiskFingerprint>(`/repositories/${id}/risk-fingerprint`, 'Failed to fetch risk fingerprint'),

  getChangeImpactPredictions: (id: number) =>
    requestJson<ChangeImpactPrediction[]>(`/repositories/${id}/change-impact`, 'Failed to fetch change impact predictions'),

  predictChangeImpact: (id: number, targetFile: string) =>
    requestJson<ChangeImpactPrediction>(`/repositories/${id}/change-impact`, 'Failed to predict change impact', {
      method: 'POST',
      body: JSON.stringify({ target_file: targetFile }),
    }),

  getRiskTimeline: (id: number) =>
    requestJson<RiskTimelineResponse>(`/repositories/${id}/risk-timeline`, 'Failed to fetch risk timeline'),

  getOwnershipRisk: (id: number) =>
    requestJson<OwnershipResponse>(`/repositories/${id}/ownership-risk`, 'Failed to fetch ownership risk data'),

  getRiskGraph: (id: number) =>
    requestJson<PropagationGraphResponse>(`/repositories/${id}/risk-graph`, 'Failed to fetch risk propagation graph'),

  getFixPriority: (id: number) =>
    requestJson<{ repository_id: number; items: FixPriorityItem[] }>(`/repositories/${id}/fix-priority`, 'Failed to fetch fix priority items'),

  getContractConsistency: (id: number) =>
    requestJson<ContractConsistencyResponse>(`/repositories/${id}/contract-consistency`, 'Failed to fetch contract consistency findings'),

  getEvaluation: (id: number) =>
    requestJson<EvaluationResponse>(`/repositories/${id}/evaluation`, 'Failed to fetch evaluation metrics'),

  getReportDownloadUrl: (id: number, format: 'markdown' | 'json' = 'markdown'): string =>
    `${API_BASE}/repositories/${id}/report?format=${format}`,
};
