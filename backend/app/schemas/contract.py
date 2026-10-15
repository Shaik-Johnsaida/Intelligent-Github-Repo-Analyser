from typing import Any, Optional
from pydantic import BaseModel

class ContractFinding(BaseModel):
    id: int
    finding_type: str
    artifact_a: str
    artifact_b: str
    conflict: str
    evidence: dict[str, Any]
    severity: str

class ContractCoverage(BaseModel):
    assessment: str # COMPREHENSIVE, PARTIAL, LIMITED
    artifacts_examined: list[str]
    artifacts_examined_count: int
    contracts_checked: int
    checks_passed: int
    checks_failed: int
    skipped_checks: list[str]

class ContractConsistencyResponse(BaseModel):
    repository_id: int
    total_findings: int
    high_severity_count: int
    findings: list[ContractFinding]
    coverage: Optional[ContractCoverage] = None

class AblationMetric(BaseModel):
    model_variant: str
    description: str
    precision: float
    recall: float
    f1_score: float
    pr_auc: Optional[float] = None
    roc_auc: float
    brier_score: float
    std_f1: Optional[float] = None
    fold_details: Optional[list[dict[str, Any]]] = None

class EvaluationResponse(BaseModel):
    repository_id: int
    is_experiment_valid: bool
    sample_size: int
    positive_labels: int
    negative_labels: int
    positive_rate_pct: Optional[float] = None
    baselines: Optional[list[dict[str, Any]]] = None
    ablation_results: list[AblationMetric]
    leakage_audit: Optional[dict[str, Any]] = None
    conclusion: str
