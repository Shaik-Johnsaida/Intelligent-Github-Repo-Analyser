import logging
from pathlib import Path
from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.comparison_helpers import resolve_comparison_pair
from app.config import settings
from app.models.repository import Repository
from app.repository_mining.cloner import force_remove_tree
from app.schemas.repository import RepoSummary

logger = logging.getLogger(__name__)

__all__ = [
    "enrich_repo_summary",
    "resolve_comparison_pair",
    "delete_cloned_folders",
    "get_repo_or_404",
]


def enrich_repo_summary(repo: Repository, outcome: Optional[str] = None, message: Optional[str] = None) -> RepoSummary:
    summary = RepoSummary.model_validate(repo)
    snaps = sorted(repo.snapshots or [], key=lambda s: (s.created_at, s.id))
    summary.snapshot_count = len(snaps)
    summary.recent_scores = [round(float(s.overall_score), 1) for s in snaps[-10:]]
    if snaps:
        summary.latest_commit_sha = snaps[-1].commit_sha
    elif repo.stats and isinstance(repo.stats, dict):
        summary.latest_commit_sha = repo.stats.get("commit_sha")

    if outcome is not None:
        summary.analysis_outcome = outcome
        summary.outcome_message = message
    elif repo.status == "completed":
        if len(snaps) == 1:
            summary.analysis_outcome = "baseline_saved"
            summary.outcome_message = "Baseline saved. Analyse again after your changes to see the difference."
        elif len(snaps) >= 2:
            summary.analysis_outcome = "comparison_ready"
            summary.outcome_message = "New analysis complete. Comparison with the previous snapshot is ready."
    return summary


def delete_cloned_folders(repo: Repository) -> None:
    storage_root = Path(settings.REPOS_STORAGE_DIR).resolve()
    candidates = ([Path(repo.local_path)] if repo.local_path else []) + [
        storage_root / f"{repo.owner}_{repo.name}"
    ]
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
            if resolved != storage_root and resolved.is_relative_to(storage_root) and resolved.exists():
                force_remove_tree(resolved)
        except OSError:
            logger.warning("Failed to remove cloned repository directory for repo_id=%s", repo.id)


def get_repo_or_404(repo_id: int, db: Session) -> Repository:
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo
