from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel

class ChangeImpactRequest(BaseModel):
    target_file: str

class ChangeImpactResponse(BaseModel):
    target_file: str
    risk_score: float
    risk_level: str # LOW, MEDIUM, HIGH, CRITICAL
    confidence: str # HIGH, MEDIUM, LOW, INSUFFICIENT_EVIDENCE
    predicted_affected_files: list[str]
    predicted_affected_modules: list[str]
    estimated_change_scope: str # ISOLATED, LOCAL, MODERATE, EXTENSIVE
    historical_evidence: dict[str, Any]
    contributing_factors: list[str]
    explanation: str

class GraphNode(BaseModel):
    id: str
    name: str
    path: str
    type: str # source_module
    risk_score: float
    risk_level: str
    complexity: float
    churn: int
    direct_dependencies_count: int
    direct_dependents_count: int

class GraphEdge(BaseModel):
    source: str
    target: str
    relationship_type: str # AST_IMPORT, CO_CHANGE
    weight: float
    evidence: str

class BlastRadiusItem(BaseModel):
    target_file: str
    intrinsic_risk_score: float
    propagation_impact_score: float
    scope_estimate: str
    direct_affected: list[str]
    potentially_affected: list[str]
    high_risk_dependents: list[str]
    explanation: str

class PropagationGraphResponse(BaseModel):
    repository_id: int
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    blast_radius_summary: list[dict[str, Any]]

class FixPriorityItem(BaseModel):
    rank: int
    target_path: str
    priority: str # CRITICAL, HIGH, MEDIUM, LOW
    risk_score: float
    risk_reduction_potential: Optional[float] = None
    remediation_effort: Optional[str] = "MEDIUM"
    ranking_rationale: Optional[str] = None
    confidence: Optional[str] = "HIGH"
    evidence: dict[str, Any]
    contributing_signals: dict[str, Any]
    affected_components: list[str]
    recommended_investigation: str

class FixPriorityResponse(BaseModel):
    repository_id: int
    items: list[FixPriorityItem]

class ModuleOwnership(BaseModel):
    module_path: str
    criticality: str # CRITICAL, HIGH, MEDIUM, LOW
    top_contributor: str
    top_contributor_share: float
    module_hhi: Optional[float] = None
    knowledge_concentration_risk: str # CRITICAL, HIGH, MEDIUM, LOW
    contributors: dict[str, float]
    evidence: list[str]

class OwnershipResponse(BaseModel):
    repository_id: int
    overall_concentration_score: float
    socio_technical_risk_score: Optional[float] = None
    concentration_level: str
    socio_technical_level: Optional[str] = None
    formula_explanation: Optional[str] = None
    modules: list[ModuleOwnership]
    contributors_summary: list[dict[str, Any]]
