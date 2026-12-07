import logging
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.api.repository_helpers import (
    delete_cloned_folders,
    enrich_repo_summary as _enrich_repo_summary,
    get_repo_or_404,
    resolve_comparison_pair,
)
from app.config import settings
from app.database import get_db
from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot
from app.repository_mining.cloner import RepositoryCloner, SafeAnalysisError
from app.schemas.comparison import ComparisonResponse, RepositoryHistoryResponse
from app.schemas.repository import RepoCreateRequest, RepoDetailResponse, RepoSummary
from app.security import limiter, verify_api_key
from app.services.comparison import ComparisonService, to_snapshot_summary
from app.services.pipeline import AnalysisPipeline

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/repositories", tags=["Repositories"])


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
            progress_stage = "Queued",
            progress_percent=0.0,
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)

    AnalysisPipeline.mark_queued(repo.id)
    background_tasks.add_task(AnalysisPipeline.execute, repo.id)
    return _enrich_repo_summary(repo, outcome="queued")


@router.get("", response_model=list[RepoSummary])
def list_repositories(db: Session = Depends(get_db)):
    repos = db.query(Repository).order_by(Repository.created_at.desc()).all()
    return [_enrich_repo_summary(r) for r in repos]


@router.get("/{repo_id}", response_model=RepoDetailResponse)
def get_repository(repo_id: int, db: Session = Depends(get_db)):
    repo = get_repo_or_404(repo_id, db)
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
    repo = get_repo_or_404(repo_id, db)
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
    repo = get_repo_or_404(repo_id, db)
    snapshots = (
        db.query(AnalysisSnapshot)
        .filter(AnalysisSnapshot.repo_id == repo.id)
        .order_by(AnalysisSnapshot.created_at.desc(), AnalysisSnapshot.id.desc())
        .all()
    )
    from_snap, to_snap, fallback = resolve_comparison_pair(repo, snapshots, from_snapshot_id, to_snapshot_id)
    if fallback is not None:
        return fallback
    return ComparisonService.compare_snapshots(repo, from_snap, to_snap)


@router.delete("/{repo_id}", dependencies=[Depends(verify_api_key)])
def delete_repository(repo_id: int, db: Session = Depends(get_db)):
    repo = get_repo_or_404(repo_id, db)
    if repo.status == "analyzing":
        raise HTTPException(
            status_code=409,
            detail="Cannot delete repository while analysis is in progress.",
        )

    delete_cloned_folders(repo)
    db.delete(repo)
    db.commit()
    logger.info("Deleted analysis data for repo_id=%s (%s/%s)", repo_id, repo.owner, repo.name)
    return {"status": "deleted", "repository_id": repo_id}
