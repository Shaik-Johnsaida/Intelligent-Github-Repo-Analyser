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
  if (includeJson) {
    headers['Content-Type'] = 'application/json';
  }
  if (API_KEY) {
    headers['X-API-Key'] = API_KEY;
  }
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

export const api = {
  async listRepositories(): Promise<RepositorySummary[]> {
    const res = await fetch(`${API_BASE}/repositories`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to load repositories'));
    return res.json();
  },

  async analyzeRepository(url: string, force = false): Promise<RepositorySummary> {
    const res = await fetch(`${API_BASE}/repositories/analyze`, {
      method: 'POST',
      headers: buildHeaders(true),
      body: JSON.stringify({ url, force })
    });
    if (!res.ok) {
      throw new Error(await parseError(res, 'Failed to submit repository for analysis'));
    }
    return res.json();
  },

  async deleteRepository(id: number): Promise<{ status: string; repository_id: number }> {
    const res = await fetch(`${API_BASE}/repositories/${id}`, {
      method: 'DELETE',
      headers: buildHeaders(false)
    });
    if (!res.ok) {
      throw new Error(await parseError(res, 'Failed to delete repository analysis'));
    }
    return res.json();
  },

  async getRepository(id: number): Promise<RepositoryDetail> {
    const res = await fetch(`${API_BASE}/repositories/${id}`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to load repository details'));
    return res.json();
  },

  async getRepositoryHistory(id: number): Promise<RepositoryHistoryResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/history`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to load snapshot history'));
    return res.json();
  },

  async compareSnapshots(id: number, fromId?: number, toId?: number): Promise<ComparisonResponse> {
    const params = new URLSearchParams();
    if (fromId !== undefined) params.set('from', String(fromId));
    if (toId !== undefined) params.set('to', String(toId));
    const qs = params.toString() ? `?${params.toString()}` : '';
    const res = await fetch(`${API_BASE}/repositories/${id}/compare${qs}`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to compare repository snapshots'));
    return res.json();
  },

  async getRiskFingerprint(id: number): Promise<RiskFingerprint> {
    const res = await fetch(`${API_BASE}/repositories/${id}/risk-fingerprint`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to fetch risk fingerprint'));
    return res.json();
  },

  async getChangeImpactPredictions(id: number): Promise<ChangeImpactPrediction[]> {
    const res = await fetch(`${API_BASE}/repositories/${id}/change-impact`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to fetch change impact predictions'));
    return res.json();
  },

  async predictChangeImpact(id: number, targetFile: string): Promise<ChangeImpactPrediction> {
    const res = await fetch(`${API_BASE}/repositories/${id}/change-impact`, {
      method: 'POST',
      headers: buildHeaders(true),
      body: JSON.stringify({ target_file: targetFile })
    });
    if (!res.ok) {
      throw new Error(await parseError(res, 'Failed to predict change impact'));
    }
    return res.json();
  },

  async getRiskTimeline(id: number): Promise<RiskTimelineResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/risk-timeline`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to fetch risk timeline'));
    return res.json();
  },

  async getOwnershipRisk(id: number): Promise<OwnershipResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/ownership-risk`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to fetch ownership risk data'));
    return res.json();
  },

  async getRiskGraph(id: number): Promise<PropagationGraphResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/risk-graph`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to fetch risk propagation graph'));
    return res.json();
  },

  async getFixPriority(id: number): Promise<{ repository_id: number; items: FixPriorityItem[] }> {
    const res = await fetch(`${API_BASE}/repositories/${id}/fix-priority`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to fetch fix priority items'));
    return res.json();
  },

  async getContractConsistency(id: number): Promise<ContractConsistencyResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/contract-consistency`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to fetch contract consistency findings'));
    return res.json();
  },

  async getEvaluation(id: number): Promise<EvaluationResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/evaluation`, { headers: buildHeaders() });
    if (!res.ok) throw new Error(await parseError(res, 'Failed to fetch evaluation metrics'));
    return res.json();
  },

  getReportDownloadUrl(id: number, format: 'markdown' | 'json' = 'markdown'): string {
    return `${API_BASE}/repositories/${id}/report?format=${format}`;
  }
};
