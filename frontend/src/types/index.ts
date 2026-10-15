export interface RepositorySummary {
  id: number;
  url: string;
  name: string;
  owner: string;
  default_branch: string;
  status: 'pending' | 'analyzing' | 'completed' | 'failed';
  progress_stage: string;
  progress_percent: number;
  error_message?: string;
  created_at: string;
  analyzed_at?: string;
  stats?: {
    total_files: number;
    source_files_count?: number;
    total_loc: number;
    source_loc?: number;
    primary_language: string;
    language_percentages: Record<string, number>;
    total_commits: number;
    total_dependencies: number;
    has_tests: boolean;
    test_protection_ratio: number;
    total_contributors: number;
    contract_findings_count: number;
    contract_coverage?: ContractCoverage;
  };
}

export interface RepositoryDetail extends RepositorySummary {
  overall_risk_score?: number;
  overall_risk_level?: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  critical_findings_count: number;
  high_priority_modules_count: number;
  contract_inconsistencies_count: number;
  ownership_risks_count: number;
}

export interface RiskDimension {
  name: string;
  score: number;
  level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  evidence: string[];
  contributing_factors: string[];
  responsible_components: string[];
  metrics: Record<string, any>;
}

export interface RiskFingerprint {
  repository_id: number;
  overall_score: number;
  overall_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  confidence: 'HIGH' | 'MEDIUM' | 'LOW' | 'INSUFFICIENT_EVIDENCE';
  dimensions: Record<string, RiskDimension>;
  weights?: Record<string, number>;
  summary: string;
  created_at: string;
}

export interface ChangeImpactPrediction {
  target_file: string;
  risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  confidence: 'HIGH' | 'MEDIUM' | 'LOW' | 'INSUFFICIENT_EVIDENCE';
  predicted_affected_files: string[];
  predicted_affected_modules: string[];
  estimated_change_scope: 'ISOLATED' | 'LOCAL' | 'MODERATE' | 'EXTENSIVE';
  historical_evidence: Record<string, any>;
  contributing_factors: string[];
  explanation: string;
}

export interface RootCauseEvent {
  event_type: string;
  description: string;
  association: string;
  evidence: Record<string, any>;
}

export interface RiskTimelinePoint {
  period: string;
  commit_hash?: string;
  risk_score: number;
  risk_delta: number;
  score_type?: string;
  recorded_at: string;
  shift_explanation?: string;
  contributing_events: string[];
  root_cause_analysis: RootCauseEvent[];
  metrics?: Record<string, any>;
}

export interface RiskTimelineResponse {
  repository_id: number;
  timeline: RiskTimelinePoint[];
  overall_trend: 'INCREASING' | 'DECREASING' | 'STABLE' | 'VOLATILE';
  trajectory_summary?: string;
  significant_shifts: any[];
}

export interface ModuleOwnership {
  module_path: string;
  criticality: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  top_contributor: string;
  top_contributor_share: number;
  module_hhi?: number;
  knowledge_concentration_risk: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  contributors: Record<string, number>;
  evidence: string[];
}

export interface OwnershipResponse {
  repository_id: number;
  overall_concentration_score: number;
  socio_technical_risk_score?: number;
  concentration_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  socio_technical_level?: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  formula_explanation?: string;
  critical_concentrated_modules?: string[];
  modules: ModuleOwnership[];
  contributors_summary: {
    name: string;
    email: string;
    commit_count: number;
    commit_percentage: number;
    lines_added: number;
    lines_deleted: number;
  }[];
}

export interface GraphNode {
  id: string;
  name: string;
  path: string;
  type: string;
  risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  complexity: number;
  churn: number;
  direct_dependencies_count: number;
  direct_dependents_count: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  relationship_type: string;
  weight: number;
  evidence: string;
}

export interface BlastRadiusSummary {
  target_file: string;
  intrinsic_risk_score: number;
  propagation_impact_score: number;
  scope_estimate: 'ISOLATED' | 'LOCAL' | 'MODERATE' | 'EXTENSIVE';
  direct_affected: string[];
  potentially_affected: string[];
  high_risk_dependents: string[];
  explanation: string;
}

export interface PropagationGraphResponse {
  repository_id: number;
  nodes: GraphNode[];
  edges: GraphEdge[];
  blast_radius_summary: BlastRadiusSummary[];
}

export interface FixPriorityItem {
  rank: number;
  target_path: string;
  priority: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  risk_score: number;
  post_remediation_score?: number;
  risk_reduction_potential?: number;
  risk_reduction_pct?: number;
  remediation_effort?: 'LOW' | 'MEDIUM' | 'HIGH';
  ranking_rationale?: string;
  confidence?: string;
  evidence: Record<string, any>;
  contributing_signals: Record<string, number>;
  affected_components: string[];
  recommended_investigation: string;
}

export interface ContractFinding {
  id: number;
  finding_type: string;
  artifact_a: string;
  artifact_b: string;
  conflict: string;
  evidence: Record<string, any>;
  severity: 'HIGH' | 'MEDIUM' | 'LOW';
}

export interface ContractCoverage {
  assessment: 'COMPREHENSIVE' | 'PARTIAL' | 'LIMITED';
  artifacts_examined: string[];
  artifacts_examined_count: number;
  contracts_checked: number;
  checks_passed: number;
  checks_failed: number;
  skipped_checks: string[];
}

export interface ContractConsistencyResponse {
  repository_id: number;
  total_findings: number;
  high_severity_count: number;
  findings: ContractFinding[];
  coverage?: ContractCoverage;
}

export interface FoldDetail {
  fold: number;
  train_size: number;
  test_size: number;
  positive_test_count: number;
  precision: number;
  recall: number;
  f1_score: number;
  pr_auc: number;
}

export interface AblationMetric {
  model_variant: string;
  description: string;
  precision: number;
  recall: number;
  f1_score: number;
  pr_auc?: number;
  roc_auc: number;
  brier_score: number;
  std_f1?: number;
  fold_details?: FoldDetail[];
}

export interface EvaluationBaseline {
  baseline_name: string;
  description: string;
  f1_score: number;
}

export interface LeakageAudit {
  audit_passed: boolean;
  target_variable: string;
  excluded_features: string[];
  data_leakage_prevented: boolean;
  preprocessing_isolated_to_train_folds?: boolean;
}

export interface EvaluationResponse {
  repository_id: number;
  is_experiment_valid: boolean;
  sample_size: number;
  positive_labels: number;
  negative_labels: number;
  positive_rate_pct?: number;
  baselines?: EvaluationBaseline[];
  ablation_results: AblationMetric[];
  leakage_audit?: LeakageAudit;
  conclusion: string;
}
