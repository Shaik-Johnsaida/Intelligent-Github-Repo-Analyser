from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, HttpUrl, Field

class RepoCreateRequest(BaseModel):
    url: str = Field(..., description="GitHub repository URL or local repository path")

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

    class Config:
        from_attributes = True

class RepoDetailResponse(RepoSummary):
    overall_risk_score: Optional[float] = None
    overall_risk_level: Optional[str] = None
    critical_findings_count: int = 0
    high_priority_modules_count: int = 0
    contract_inconsistencies_count: int = 0
    ownership_risks_count: int = 0
