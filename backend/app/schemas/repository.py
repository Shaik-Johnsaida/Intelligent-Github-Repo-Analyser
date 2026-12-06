from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict, Field


class RepoCreateRequest(BaseModel):
    url: str = Field(..., description="Canonical GitHub repository URL (https://github.com/owner/repo)")
    force: bool = Field(default=False, description="Force re-analysis even if HEAD commit matches the latest snapshot")


class RepoSummary(BaseModel):
    id: int
    url: str
    name: str
    owner: str
    default_branch: str
    status: str
    progress_stage: str
    progress_percent: float
    error_message: Optional[str] = None
    created_at: datetime
    analyzed_at: Optional[datetime] = None
    stats: Optional[dict[str, Any]] = None
    latest_commit_sha: Optional[str] = None
    snapshot_count: int = 0
    recent_scores: list[float] = []
    analysis_outcome: Optional[str] = None
    outcome_message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class RepoDetailResponse(RepoSummary):
    overall_risk_score: Optional[float] = None
    overall_risk_level: Optional[str] = None
    critical_findings_count: int = 0
    high_priority_modules_count: int = 0
    contract_inconsistencies_count: int = 0
    ownership_risks_count: int = 0
