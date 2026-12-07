import logging
from pathlib import Path
from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot
from app.repository_mining.cloner import force_remove_tree
from app.schemas.comparison import ComparisonResponse
from app.schemas.repository import RepoSummary
from app.services.comparison import to_snapshot_summary

logger = logging.getLogger(__name__)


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


def resolve_comparison_pair(
    repo: Repository,
    snapshots: list[AnalysisSnapshot],
    from_snapshot_id: Optional[int],
    to_snapshot_id: Optional[int],
) -> tuple[Optional[AnalysisSnapshot], Optional[AnalysisSnapshot], Optional[ComparisonResponse]]:
    if len(snapshots) < 2 and from_snapshot_id is None and to_snapshot_id is None:
        latest = to_snapshot_summary(snapshots[0]) if snapshots else None
        msg = (
            "Baseline saved. Analyse again after your changes to see the difference."
            if len(snapshots) == 1
            else "No completed analysis snapshots exist yet for this repository."
        )
        return None, None, ComparisonResponse(
            repository_id=repo.id,
            has_comparison=False,
            verdict_threshold=2.0,
            verdict="Insufficient history",
            summary=msg,
            to_snapshot=latest,
        )

    to_snap = snapshots[0] if to_snapshot_id is None else next((s for s in snapshots if s.id == to_snapshot_id), None)
    if not to_snap:
        raise HTTPException(status_code=404, detail=f"Target snapshot {to_snapshot_id} not found for this repository.")

    if from_snapshot_id is not None:
        from_snap = next((s for s in snapshots if s.id == from_snapshot_id), None)
        if not from_snap:
            raise HTTPException(status_code=404, detail=f"Baseline snapshot {from_snapshot_id} not found for this repository.")
        return from_snap, to_snap, None

    to_idx = next((i for i, s in enumerate(snapshots) if s.id == to_snap.id), 0)
    if to_idx + 1 >= len(snapshots):
        return None, None, ComparisonResponse(
            repository_id=repo.id,
            has_comparison=False,
            verdict_threshold=2.0,
            verdict="Insufficient history",
            summary="Baseline saved. Analyse again after your changes to see the difference.",
            to_snapshot=to_snapshot_summary(to_snap),
        )
    return snapshots[to_idx + 1], to_snap, None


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
