from typing import Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.repository_helpers import enrich_repo_summary
from app.models.repository import Repository
from app.models.snapshot import AnalysisSnapshot
from app.repository_mining.cloner import RepositoryCloner, SafeAnalysisError
from app.schemas.repository import RepoSummary
from app.services.pipeline import AnalysisPipeline


def prepare_repository_for_analysis(
    canonical_url: str,
    owner: str,
    name: str,
    force: bool,
    db: Session,
) -> tuple[Repository, Optional[RepoSummary]]:
    """Returns (repo, early_summary_response_or_None)."""
    repo = db.query(Repository).filter(Repository.url == canonical_url).first()
    if not repo:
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
        return repo, None

    if repo.status in ("pending", "analyzing") and AnalysisPipeline.is_running(repo.id):
        return repo, enrich_repo_summary(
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
    if repo.status == "completed" and latest_snap is not None and not force:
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
            return repo, enrich_repo_summary(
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
    return repo, None


def build_repo_detail_counts(repo: Repository) -> dict:
    return {
        "critical": sum(1 for f in repo.fix_priorities if f.priority == "CRITICAL"),
        "high": sum(1 for f in repo.fix_priorities if f.priority in ("CRITICAL", "HIGH")),
        "contracts": len(repo.contract_findings),
        "ownership": sum(1 for c in repo.contributors if c.ownership_percentage > 50.0),
    }
