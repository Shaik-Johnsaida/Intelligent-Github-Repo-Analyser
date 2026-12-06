from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class SnapshotSummary(BaseModel):
    id: int
    repo_id: int
    commit_sha: str
    short_sha: str
    created_at: datetime
    overall_score: float
    overall_level: str
    ownership_concentration: float
    totals: dict[str, int]

    model_config = ConfigDict(from_attributes=True)


class RepositoryHistoryResponse(BaseModel):
    repository_id: int
    repository_name: str
    owner: str
    snapshot_count: int
    snapshots: list[SnapshotSummary]


class DimensionDeltaItem(BaseModel):
    key: str
    name: str
    signal_group: str  # "code_state" | "history_and_people"
    before: float
    after: float
    delta: float
    weight: float
    weighted_contribution: float


class FileDeltaItem(BaseModel):
    path: str
    risk_before: float
    risk_after: float
    risk_delta: float
    complexity_before: int
    complexity_after: int
    commits_before: int
    commits_after: int
    bug_fixes_before: int
    bug_fixes_after: int
    has_test_before: bool
    has_test_after: bool
    top_owner_share_before: float
    top_owner_share_after: float
    signal_changes: list[str]
    status: str  # "modified" | "added" | "removed"


class FixPriorityDeltaItem(BaseModel):
    target_path: str
    priority_before: Optional[str] = None
    priority_after: Optional[str] = None
    risk_before: Optional[float] = None
    risk_after: Optional[float] = None
    risk_delta: Optional[float] = None
    change_type: str  # "resolved" | "new" | "still_open"


class FixPriorityChanges(BaseModel):
    resolved: list[FixPriorityDeltaItem]
    new: list[FixPriorityDeltaItem]
    still_open: list[FixPriorityDeltaItem]


class ContractFindingSummary(BaseModel):
    finding_type: str
    severity: str
    artifact_a: str
    artifact_b: str
    message: str


class ContractFindingChanges(BaseModel):
    resolved: list[ContractFindingSummary]
    newly_introduced: list[ContractFindingSummary]


class GitCommitItem(BaseModel):
    short_sha: str
    subject: str
    author_name: str
    committed_at: Optional[str] = None


class GitRangeSummary(BaseModel):
    git_available: bool
    from_sha: str
    to_sha: str
    commit_count: int
    authors_count: int
    author_names: list[str]
    files_changed_count: int
    commits: list[GitCommitItem]
    note: Optional[str] = None


class SignalGroupVerdict(BaseModel):
    group_key: str  # "code_state" | "history_and_people"
    label: str
    verdict: str
    weighted_delta: float
    dimensions: list[str]
    note: Optional[str] = None


class ComparisonResponse(BaseModel):
    repository_id: int
    has_comparison: bool
    verdict_threshold: float
    verdict: str  # "Risk increased" | "Risk decreased" | "No meaningful change" | "Insufficient history"
    overall_before: Optional[float] = None
    overall_after: Optional[float] = None
    overall_delta: float = 0.0
    contributions_sum: float = 0.0
    summary: str
    from_snapshot: Optional[SnapshotSummary] = None
    to_snapshot: Optional[SnapshotSummary] = None
    dimensions: list[DimensionDeltaItem] = []
    code_state_verdict: Optional[SignalGroupVerdict] = None
    history_people_verdict: Optional[SignalGroupVerdict] = None
    top_files_risen: list[FileDeltaItem] = []
    top_files_fell: list[FileDeltaItem] = []
    fix_priority_changes: Optional[FixPriorityChanges] = None
    contract_changes: Optional[ContractFindingChanges] = None
    git_changes: Optional[GitRangeSummary] = None
