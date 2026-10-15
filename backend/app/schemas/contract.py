from typing import Any
from pydantic import BaseModel

class ContractFinding(BaseModel):
    id: int
    finding_type: str
    artifact_a: str
    artifact_b: str
    conflict: str
    evidence: dict[str, Any]
    severity: str

class ContractConsistencyResponse(BaseModel):
    repository_id: int
    total_findings: int
    high_severity_count: int
    findings: list[ContractFinding]

class AblationMetric(BaseModel):
    model_variant: str
    description: str
    precision: float
    recall: float
    f1_score: float
    roc_auc: float
    brier_score: float

class EvaluationResponse(BaseModel):
    repository_id: int
    ablation_results: list[AblationMetric]
    conclusion: str
