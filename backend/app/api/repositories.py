from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.repository import Repository
from app.schemas.repository import RepoCreateRequest, RepoSummary, RepoDetailResponse
from app.services.pipeline import AnalysisPipeline

router = APIRouter(prefix="/repositories", tags=["Repositories"])

@router.post("/analyze", response_model=RepoSummary)
def analyze_repository(
    request: RepoCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    clean_url = request.url.strip()
    if not clean_url:
        raise HTTPException(status_code=400, detail="Repository URL or path is required.")

    # Check if exists
    repo = db.query(Repository).filter(Repository.url == clean_url).first()
    if not repo:
        repo = Repository(
            url=clean_url,
            name=clean_url.split("/")[-1].replace(".git", ""),
            owner=clean_url.split("/")[-2] if "/" in clean_url else "local",
            status="pending",
            progress_stage="Queued",
            progress_percent=0.0
        )
        db.add(repo)
        db.commit()
        db.refresh(repo)

    # Launch background analysis
    background_tasks.add_task(AnalysisPipeline.execute, repo.id, db)
    return repo

@router.get("", response_model=list[RepoSummary])
def list_repositories(db: Session = Depends(get_db)):
    return db.query(Repository).order_by(Repository.created_at.desc()).all()

@router.get("/{repo_id}", response_model=RepoDetailResponse)
def get_repository(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    res = RepoDetailResponse.from_orm(repo)
    if repo.risk_fingerprint:
        res.overall_risk_score = repo.risk_fingerprint.overall_score
        res.overall_risk_level = repo.risk_fingerprint.overall_level

    res.critical_findings_count = len([f for f in repo.fix_priorities if f.priority == "CRITICAL"])
    res.high_priority_modules_count = len([f for f in repo.fix_priorities if f.priority in ("CRITICAL", "HIGH")])
    res.contract_inconsistencies_count = len(repo.contract_findings)
    res.ownership_risks_count = len([c for c in repo.contributors if c.ownership_percentage > 50.0])

    return res
