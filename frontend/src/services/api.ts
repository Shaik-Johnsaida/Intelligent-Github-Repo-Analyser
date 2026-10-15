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
  EvaluationResponse
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

export const api = {
  async listRepositories(): Promise<RepositorySummary[]> {
    const res = await fetch(`${API_BASE}/repositories`);
    if (!res.ok) throw new Error('Failed to load repositories');
    return res.json();
  },

  async analyzeRepository(url: string): Promise<RepositorySummary> {
    const res = await fetch(`${API_BASE}/repositories/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to submit repository for analysis');
    }
    return res.json();
  },

  async getRepository(id: number): Promise<RepositoryDetail> {
    const res = await fetch(`${API_BASE}/repositories/${id}`);
    if (!res.ok) throw new Error('Failed to load repository details');
    return res.json();
  },

  async getRiskFingerprint(id: number): Promise<RiskFingerprint> {
    const res = await fetch(`${API_BASE}/repositories/${id}/risk-fingerprint`);
    if (!res.ok) throw new Error('Failed to fetch risk fingerprint');
    return res.json();
  },

  async getChangeImpactPredictions(id: number): Promise<ChangeImpactPrediction[]> {
    const res = await fetch(`${API_BASE}/repositories/${id}/change-impact`);
    if (!res.ok) throw new Error('Failed to fetch change impact predictions');
    return res.json();
  },

  async predictChangeImpact(id: number, targetFile: string): Promise<ChangeImpactPrediction> {
    const res = await fetch(`${API_BASE}/repositories/${id}/change-impact`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_file: targetFile })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to predict change impact');
    }
    return res.json();
  },

  async getRiskTimeline(id: number): Promise<RiskTimelineResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/risk-timeline`);
    if (!res.ok) throw new Error('Failed to fetch risk timeline');
    return res.json();
  },

  async getOwnershipRisk(id: number): Promise<OwnershipResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/ownership-risk`);
    if (!res.ok) throw new Error('Failed to fetch ownership risk data');
    return res.json();
  },

  async getRiskGraph(id: number): Promise<PropagationGraphResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/risk-graph`);
    if (!res.ok) throw new Error('Failed to fetch risk propagation graph');
    return res.json();
  },

  async getFixPriority(id: number): Promise<{ repository_id: number; items: FixPriorityItem[] }> {
    const res = await fetch(`${API_BASE}/repositories/${id}/fix-priority`);
    if (!res.ok) throw new Error('Failed to fetch fix priority items');
    return res.json();
  },

  async getContractConsistency(id: number): Promise<ContractConsistencyResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/contract-consistency`);
    if (!res.ok) throw new Error('Failed to fetch contract consistency findings');
    return res.json();
  },

  async getEvaluation(id: number): Promise<EvaluationResponse> {
    const res = await fetch(`${API_BASE}/repositories/${id}/evaluation`);
    if (!res.ok) throw new Error('Failed to fetch evaluation metrics');
    return res.json();
  },

  getReportDownloadUrl(id: number, format: 'markdown' | 'json' = 'markdown'): string {
    return `${API_BASE}/repositories/${id}/report?format=${format}`;
  }
};
