export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type ConfidenceLevel = 'HIGH' | 'MEDIUM' | 'LOW' | 'INSUFFICIENT_EVIDENCE';
export type ChangeScope = 'ISOLATED' | 'LOCAL' | 'MODERATE' | 'EXTENSIVE';

export type EvidenceValue =
  | string
  | number
  | boolean
  | null
  | undefined
  | EvidenceValue[]
  | { [key: string]: EvidenceValue };

export type EvidenceData =
  | Record<string, EvidenceValue>
  | EvidenceValue[]
  | RootCauseEvent[]
  | string
  | null;

export interface RepositorySummary {
  id: number;
  url: string;
  name: string;
  owner: string;
  default_branch: string;
  status: 'pending' | 'analyzing' | 'completed' | 'failed';
  progress_stage: string;
  progress_percent: number;
  error_message?: string | null;
  created_at: string;
  analyzed_at?: string | null;
  latest_commit_sha?: string | null;
  snapshot_count: number;
  recent_scores: number[];
  analysis_outcome?: 'baseline_saved' | 'unchanged_head' | 'comparison_ready' | 'queued' | string | null;
  outcome_message?: string | null;
  stats?: {
    commit_sha?: string;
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
  overall_risk_score?: number | null;
  overall_risk_level?: RiskLevel | null;
  critical_findings_count: number;
  high_priority_modules_count: number;
  contract_inconsistencies_count: number;
  ownership_risks_count: number;
}

export interface RiskDimensionMetrics {
  formula?: string;
  [key: string]: EvidenceValue;
}

export interface RiskDimension {
  name: string;
  score: number;
  level: RiskLevel;
  evidence: string[];
  contributing_factors: string[];
  responsible_components: string[];
  metrics: RiskDimensionMetrics;
}

export interface RiskFingerprint {
  repository_id: number;
  overall_score: number;
  overall_level: RiskLevel;
  confidence: ConfidenceLevel;
  dimensions: Record<string, RiskDimension>;
  weights?: Record<string, number>;
  summary: string;
  created_at: string;
}

export interface ChangeImpactPrediction {
  target_file: string;
  risk_score: number;
  risk_level: RiskLevel;
  confidence: ConfidenceLevel;
  predicted_affected_files: string[];
  predicted_affected_modules: string[];
  estimated_change_scope: ChangeScope;
  historical_evidence: Record<string, EvidenceValue>;
  contributing_factors: string[];
  explanation: string;
}

export interface RootCauseEvent {
  event_type: string;
  description: string;
  association: string;
  evidence: Record<string, EvidenceValue>;
}

export interface RiskTimelinePoint {
  period: string;
  commit_hash?: string | null;
  risk_score: number;
  risk_delta: number;
  score_type?: string;
  recorded_at: string;
  shift_explanation?: string | null;
  contributing_events: string[];
  root_cause_analysis: RootCauseEvent[];
  metrics?: Record<string, EvidenceValue>;
}

export interface RiskTimelineResponse {
  repository_id: number;
  timeline: RiskTimelinePoint[];
  overall_trend: 'INCREASING' | 'DECREASING' | 'STABLE' | 'VOLATILE';
  trajectory_summary?: string;
  significant_shifts: RiskTimelinePoint[];
}

export interface ModuleOwnership {
  module_path: string;
  criticality: RiskLevel;
  top_contributor: string;
  top_contributor_share: number;
  module_hhi?: number;
  knowledge_concentration_risk: RiskLevel;
  contributors: Record<string, number>;
  evidence: string[];
}

export interface ContributorSummary {
  name: string;
  contributor_id?: string | null;
  commit_count: number;
  commit_percentage: number;
  lines_added: number;
  lines_deleted: number;
}

export interface OwnershipResponse {
  repository_id: number;
  overall_concentration_score: number;
  socio_technical_risk_score?: number;
  concentration_level: RiskLevel;
  socio_technical_level?: RiskLevel;
  formula_explanation?: string;
  critical_concentrated_modules?: string[];
  modules: ModuleOwnership[];
  contributors_summary: ContributorSummary[];
}

export interface GraphNode {
  id: string;
  name: string;
  path: string;
  type: string;
  risk_score: number;
  risk_level: RiskLevel;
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
  scope_estimate: ChangeScope;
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
  priority: RiskLevel;
  risk_score: number;
  post_remediation_score?: number;
  risk_reduction_potential?: number;
  risk_reduction_pct?: number;
  remediation_effort?: 'LOW' | 'MEDIUM' | 'HIGH';
  ranking_rationale?: string;
  confidence?: string;
  evidence: Record<string, EvidenceValue>;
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
  evidence: Record<string, EvidenceValue>;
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

export interface SnapshotSummary {
  id: number;
  repo_id: number;
  commit_sha: string;
  short_sha: string;
  created_at: string;
  overall_score: number;
  overall_level: RiskLevel | string;
  ownership_concentration: number;
  totals: {
    files?: number;
    source_files?: number;
    loc?: number;
    source_loc?: number;
    commits?: number;
    contributors?: number;
  };
}

export interface RepositoryHistoryResponse {
  repository_id: number;
  repository_name: string;
  owner: string;
  snapshot_count: number;
  snapshots: SnapshotSummary[];
}

export interface DimensionDeltaItem {
  key: string;
  name: string;
  signal_group: 'code_state' | 'history_and_people';
  before: number;
  after: number;
  delta: number;
  weight: number;
  weighted_contribution: number;
}

export interface FileDeltaItem {
  path: string;
  risk_before: number;
  risk_after: number;
  risk_delta: number;
  complexity_before: number;
  complexity_after: number;
  commits_before: number;
  commits_after: number;
  bug_fixes_before: number;
  bug_fixes_after: number;
  has_test_before: boolean;
  has_test_after: boolean;
  top_owner_share_before: number;
  top_owner_share_after: number;
  signal_changes: string[];
  status: 'modified' | 'added' | 'removed';
}

export interface FixPriorityDeltaItem {
  target_path: string;
  priority_before?: string | null;
  priority_after?: string | null;
  risk_before?: number | null;
  risk_after?: number | null;
  risk_delta?: number | null;
  change_type: 'resolved' | 'new' | 'still_open';
}

export interface FixPriorityChanges {
  resolved: FixPriorityDeltaItem[];
  new: FixPriorityDeltaItem[];
  still_open: FixPriorityDeltaItem[];
}

export interface ContractFindingSummary {
  finding_type: string;
  severity: string;
  artifact_a: string;
  artifact_b: string;
  message: string;
}

export interface ContractFindingChanges {
  resolved: ContractFindingSummary[];
  newly_introduced: ContractFindingSummary[];
}

export interface GitCommitItem {
  short_sha: string;
  subject: string;
  author_name: string;
  committed_at?: string | null;
}

export interface GitRangeSummary {
  git_available: boolean;
  from_sha: string;
  to_sha: string;
  commit_count: number;
  authors_count: number;
  author_names: string[];
  files_changed_count: number;
  commits: GitCommitItem[];
  note?: string | null;
}

export interface SignalGroupVerdict {
  group_key: 'code_state' | 'history_and_people';
  label: string;
  verdict: string;
  weighted_delta: number;
  dimensions: string[];
  note?: string | null;
}

export interface ComparisonResponse {
  repository_id: number;
  has_comparison: boolean;
  verdict_threshold: number;
  verdict: 'Risk increased' | 'Risk decreased' | 'No meaningful change' | 'Insufficient history';
  overall_before?: number | null;
  overall_after?: number | null;
  overall_delta: number;
  contributions_sum: number;
  summary: string;
  from_snapshot?: SnapshotSummary | null;
  to_snapshot?: SnapshotSummary | null;
  dimensions: DimensionDeltaItem[];
  code_state_verdict?: SignalGroupVerdict | null;
  history_people_verdict?: SignalGroupVerdict | null;
  top_files_risen: FileDeltaItem[];
  top_files_fell: FileDeltaItem[];
  fix_priority_changes?: FixPriorityChanges | null;
  contract_changes?: ContractFindingChanges | null;
  git_changes?: GitRangeSummary | null;
}
