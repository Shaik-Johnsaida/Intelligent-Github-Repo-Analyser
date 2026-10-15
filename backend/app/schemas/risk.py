from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel

class RiskDimension(BaseModel):
    name: str
    score: float # 0 - 100
    level: str # LOW, MEDIUM, HIGH, CRITICAL
    evidence: list[str]
    contributing_factors: list[str]
    responsible_components: list[str]
    metrics: dict[str, Any]

class RiskFingerprintResponse(BaseModel):
    repository_id: int
    overall_score: float
    overall_level: str
    confidence: str # HIGH, MEDIUM, LOW, INSUFFICIENT_EVIDENCE
    dimensions: dict[str, RiskDimension]
    summary: str
    created_at: datetime

class RootCauseEvent(BaseModel):
    event_type: str
    description: str
    association: str # "associated with", "potential contributor", "correlated event"
    evidence: dict[str, Any]

class RiskTimelinePoint(BaseModel):
    period: str
    commit_hash: Optional[str] = None
    risk_score: float
    risk_delta: float
    score_type: Optional[str] = "PERIOD_VELOCITY"
    recorded_at: datetime
    shift_explanation: Optional[str] = None
    contributing_events: list[str]
    root_cause_analysis: list[RootCauseEvent]

class RiskTimelineResponse(BaseModel):
    repository_id: int
    timeline: list[RiskTimelinePoint]
    overall_trend: str # INCREASING, DECREASING, STABLE, VOLATILE
    trajectory_summary: Optional[str] = None
    significant_shifts: list[dict[str, Any]]
