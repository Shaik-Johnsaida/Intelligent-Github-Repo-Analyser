import logging
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot
from app.repository_mining.cloner import RepositoryCloner, SafeAnalysisError, force_remove_tree
from app.schemas.comparison import ComparisonResponse, RepositoryHistoryResponse
from app.schemas.repository import RepoCreateRequest, RepoDetailResponse, RepoSummary
from app.security import limiter, verify_api_key
from app.services.comparison import ComparisonService, to_snapshot_summary
from app.services.pipeline import AnalysisPipeline

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/repositories", tags=["Repositories"])


def _enrich_repo_summary(repo: Repository, outcome: Optional[str] = None, message: Optional[str] = None) -> RepoSummary:
    summary = RepoSummary.model_validate(repo)
    snaps = repo.snapshots or []
    summary.snapshot_count = len(snaps)
    summary.latest_commit_sha = snaps[0].commit_sha if snaps else (repo.stats or {}).get("commit_sha")
    # Chronological scores (oldest -> newest) for Home sparklines
    summary.recent_scores = [round(float(s.overall_score), 1) for s in reversed(snaps[:10])]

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


@router.post("/analyze", response_model=RepoSummary, dependencies=[Depends(verify_api_key)])
@limiter.limit(lambda: settings.RATE_LIMIT_ANALYZE)
def analyze_repository(
    request: Request,
    payload: RepoCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    clean_input = payload.url.strip()
    if not clean_input:
        raise HTTPException(
            status_code=422,
            detail="Please provide a valid GitHub repository URL (e.g. https://github.com/owner/repo).",
        )

    try:
        canonical_url, owner, name = RepositoryCloner.normalize_github_url(clean_input)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    repo = db.query(Repository).filter(Repository.url == canonical_url).first()
    if repo:
        # Block overlapping runs only when an in-process run is actively queued/executing
        if repo.status in ("pending", "analyzing") and AnalysisPipeline.is_running(repo.id):
            return _enrich_repo_summary(
                repo,
                outcome="queued",
                message="An analysis is already queued or running for this repository.",
            )

        latest_snap = (
            db.query(AnalysisSnapshot)
            .filter(AnalysisSnapshot.repo_id == repo.id)
            .order_by(AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc())
            .first()
        )

        # Fetch latest code first when re-submitting a known completed repo
        if repo.status == "completed" and latest_snap is not None and not payload.force:
            try:
                local_path, _, _, branch = RepositoryCloner.acquire_repository(repo.url)
                repo.local_path = local_path
                repo.default_branch = branch
                head_sha = RepositoryCloner.get_head_sha(local_path)
                db.commit()
                db.refresh(repo)
            except SafeAnalysisError as exc:
                raise HTTPException(status_code=502, detail=str(exc))

            if head_sha == latest_snap.commit_sha:
                return _enrich_repo_summary(
                    repo,
                    outcome="unchanged_head",
                    message="No new commits since your last analysis",
                )

        repo.status = "pending"
        repo.progress_stage = "Queued"
        repo.progress_percent = 0.0
        repo.error_message = None
        db.commit()
        db.refresh(repo)
    else:
        repo = Repository(
            url=canonical_url,
            name=name,
            owner=owner,
            status="pending",
            progress_stage="Queued",
            progress_percent=0.0,
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)

    # Background task creates and closes its own SessionLocal()
    AnalysisPipeline.mark_queued(repo.id)
    background_tasks.add_task(AnalysisPipeline.execute, repo.id)
    return _enrich_repo_summary(repo, outcome="queued")


@router.get("", response_model=list[RepoSummary])
def list_repositories(db: Session = Depends(get_db)):
    repos = db.query(Repository).order_by(Repository.created_at.desc()).all()
    return [_enrich_repo_summary(r) for r in repos]


@router.get("/{repo_id}", response_model=RepoDetailResponse)
def get_repository(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    base_summary = _enrich_repo_summary(repo)
    res = RepoDetailResponse(**base_summary.model_dump())
    if repo.risk_fingerprint:
        res.overall_risk_score = repo.risk_fingerprint.overall_score
        res.overall_risk_level = repo.risk_fingerprint.overall_level

    res.critical_findings_count = len([f for f in repo.fix_priorities if f.priority == "CRITICAL"])
    res.high_priority_modules_count = len([f for f in repo.fix_priorities if f.priority in ("CRITICAL", "HIGH")])
    res.contract_inconsistencies_count = len(repo.contract_findings)
    res.ownership_risks_count = len([c for c in repo.contributors if c.ownership_percentage > 50.0])

    return res


@router.get("/{repo_id}/history", response_model=RepositoryHistoryResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit(lambda: settings.RATE_LIMIT_READ)
def get_repository_history(request: Request, repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    snapshots = (
        db.query(AnalysisSnapshot)
        .filter(AnalysisSnapshot.repo_id == repo.id)
        .order_by(AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc())
        .all()
    )
    return RepositoryHistoryResponse(
        repository_id=repo.id,
        repository_name=repo.name,
        owner=repo.owner,
        snapshot_count=len(snapshots),
        snapshots=[to_snapshot_summary(s) for s in snapshots],
    )


@router.get("/{repo_id}/compare", response_model=ComparisonResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit(lambda: settings.RATE_LIMIT_READ)
def compare_repository_snapshots(
    request: Request,
    repo_id: int,
    from_snapshot_id: Optional[int] = Query(default=None, alias="from"),
    to_snapshot_id: Optional[int] = Query(default=None, alias="to"),
    db: Session = Depends(get_db),
):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    snapshots = (
        db.query(AnalysisSnapshot)
        .filter(AnalysisSnapshot.repo_id == repo.id)
        .order_by(AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc())
        .all()
    )

    if len(snapshots) < 2 and from_snapshot_id is None and to_snapshot_id is None:
        latest = to_snapshot_summary(snapshots[0]) if snapshots else None
        msg = (
            "Baseline saved. Analyse again after your changes to see the difference."
            if len(snapshots) == 1
            else "No completed analysis snapshots exist yet for this repository."
        )
        return ComparisonResponse(
            repository_id=repo.id,
            has_comparison=False,
            verdict_threshold=2.0,
            verdict="Insufficient history",
            summary=msg,
            to_snapshot=latest,
        )

    if to_snapshot_id is not None:
        to_snap = next((s for s in snapshots if s.id == to_snapshot_id), None)
        if not to_snap:
            raise HTTPException(status_code=404, detail=f"Target snapshot {to_snapshot_id} not found for this repository.")
    else:
        to_snap = snapshots[0]

    if from_snapshot_id is not None:
        from_snap = next((s for s in snapshots if s.id == from_snapshot_id), None)
        if not from_snap:
            raise HTTPException(status_code=404, detail=f"Baseline snapshot {from_snapshot_id} not found for this repository.")
    else:
        # Default to the snapshot immediately preceding `to_snap`
        to_idx = next((i for i, s in enumerate(snapshots) if s.id == to_snap.id), 0)
        if to_idx + 1 >= len(snapshots):
            return ComparisonResponse(
                repository_id=repo.id,
                has_comparison=False,
                verdict_threshold=2.0,
                verdict="Insufficient history",
                summary="Baseline saved. Analyse again after your changes to see the difference.",
                to_snapshot=to_snapshot_summary(to_snap),
            )
        from_snap = snapshots[to_idx + 1]

    return ComparisonService.compare_snapshots(repo, from_snap, to_snap)


@router.delete("/{repo_id}", dependencies=[Depends(verify_api_key)])
def delete_repository(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    if repo.status == "analyzing":
        raise HTTPException(
            status_code=409,
            detail="Cannot delete repository while analysis is in progress.",
        )

    storage_root = Path(settings.REPOS_STORAGE_DIR).resolve()
    candidates = []
    if repo.local_path:
        candidates.append(Path(repo.local_path))
    candidates.append(storage_root / f"{repo.owner}_{repo.name}")

    for candidate in candidates:
        try:
            resolved = candidate.resolve()
            if resolved != storage_root and resolved.is_relative_to(storage_root) and resolved.exists():
                force_remove_tree(resolved)
        except OSError:
            logger.warning("Failed to remove cloned repository directory for repo_id=%s", repo_id)

    db.delete(repo)
    db.commit()
    logger.info("Deleted analysis data for repo_id=%s (%s/%s)", repo_id, repo.owner, repo.name)
    return {"status": "deleted", "repository_id": repo_id}
