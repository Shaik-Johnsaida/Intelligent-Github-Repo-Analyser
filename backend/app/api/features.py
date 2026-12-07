from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.api.feature_serializers import (
    build_contract_consistency_response,
    build_evaluation_response,
    build_fix_priority_response,
    build_ownership_response,
    build_timeline_response,
    get_completed_repo,
    sanitize_contributors_summary as _sanitize_contributors_summary,
    serialize_change_impact,
)
from app.database import get_db
from app.models.findings import ChangeImpactRecord, RiskTimelineRecord
from app.reporting.report_generator import ReportGenerator
from app.schemas.contract import ContractConsistencyResponse, EvaluationResponse
from app.schemas.prediction import (
    ChangeImpactRequest,
    ChangeImpactResponse,
    FixPriorityResponse,
    OwnershipResponse,
    PropagationGraphResponse,
)
from app.schemas.risk import RiskFingerprintResponse, RiskTimelineResponse
from app.security import verify_api_key

router = APIRouter(prefix="/repositories", tags=["Intelligence Features"])
__all__ = ["router", "_sanitize_contributors_summary"]


@router.get("/{repo_id}/risk-fingerprint", response_model=RiskFingerprintResponse)
def get_risk_fingerprint(repo_id: int, db: Session = Depends(get_db)):
    repo = get_completed_repo(repo_id, db)
    fp = repo.risk_fingerprint
    if not fp:
        raise HTTPException(status_code=404, detail="Risk fingerprint not available.")
    return RiskFingerprintResponse(
        repository_id=repo.id,
        overall_score=fp.overall_score,
        overall_level=fp.overall_level,
        confidence=fp.confidence,
        dimensions=fp.dimensions,
        summary=fp.summary or "",
        created_at=fp.created_at,
    )


@router.post("/{repo_id}/change-impact", response_model=ChangeImpactResponse, dependencies=[Depends(verify_api_key)])
def predict_change_impact(repo_id: int, request: ChangeImpactRequest, db: Session = Depends(get_db)):
    repo = get_completed_repo(repo_id, db)
    clean_target = request.target_file.replace("\\", "/").strip()
    if not clean_target:
        raise HTTPException(status_code=422, detail="Target file path is required.")

    rec = db.query(ChangeImpactRecord).filter(
        ChangeImpactRecord.repo_id == repo.id,
        ChangeImpactRecord.target_file == clean_target,
    ).first()
    if not rec:
        raise HTTPException(
            status_code=404,
            detail=f"File '{clean_target}' was not found in the analyzed repository.",
        )
    return serialize_change_impact(rec)


@router.get("/{repo_id}/change-impact", response_model=list[ChangeImpactResponse])
def list_change_impact_predictions(repo_id: int, db: Session = Depends(get_db)):
    repo = get_completed_repo(repo_id, db)
    records = db.query(ChangeImpactRecord).filter(ChangeImpactRecord.repo_id == repo.id).all()
    return [serialize_change_impact(r) for r in records]


@router.get("/{repo_id}/risk-timeline", response_model=RiskTimelineResponse)
def get_risk_timeline(repo_id: int, db: Session = Depends(get_db)):
    repo = get_completed_repo(repo_id, db)
    points = (
        db.query(RiskTimelineRecord)
        .filter(RiskTimelineRecord.repo_id == repo.id)
        .order_by(RiskTimelineRecord.recorded_at.asc())
        .all()
    )
    return build_timeline_response(repo, points)


@router.get("/{repo_id}/root-causes")
def get_root_causes(repo_id: int, db: Session = Depends(get_db)):
    repo = get_completed_repo(repo_id, db)
    points = db.query(RiskTimelineRecord).filter(RiskTimelineRecord.repo_id == repo.id).all()
    all_causes = [
        {
            "period": p.period,
            "commit_hash": p.commit_hash,
            "risk_score": p.risk_score,
            "risk_delta": p.risk_delta,
            **cause,
        }
        for p in points
        for cause in (p.root_cause_analysis or [])
    ]
    return {"repository_id": repo.id, "root_causes": all_causes}


@router.get("/{repo_id}/ownership-risk", response_model=OwnershipResponse)
def get_ownership_risk(repo_id: int, db: Session = Depends(get_db)):
    return build_ownership_response(get_completed_repo(repo_id, db))


@router.get("/{repo_id}/risk-graph", response_model=PropagationGraphResponse)
def get_risk_graph(repo_id: int, db: Session = Depends(get_db)):
    repo = get_completed_repo(repo_id, db)
    graph = repo.propagation_graph
    if not graph:
        raise HTTPException(status_code=404, detail="Propagation graph not found.")
    return PropagationGraphResponse(
        repository_id=repo.id,
        nodes=graph.nodes,
        edges=graph.edges,
        blast_radius_summary=graph.blast_radius_summary or [],
    )


@router.get("/{repo_id}/fix-priority", response_model=FixPriorityResponse)
def get_fix_priority(repo_id: int, db: Session = Depends(get_db)):
    return build_fix_priority_response(get_completed_repo(repo_id, db))


@router.get("/{repo_id}/contract-consistency", response_model=ContractConsistencyResponse)
def get_contract_consistency(repo_id: int, db: Session = Depends(get_db)):
    return build_contract_consistency_response(get_completed_repo(repo_id, db))


@router.get("/{repo_id}/evaluation", response_model=EvaluationResponse)
def get_evaluation(repo_id: int, db: Session = Depends(get_db)):
    return build_evaluation_response(get_completed_repo(repo_id, db))


@router.get("/{repo_id}/report")
def download_report(repo_id: int, format: str = "markdown", db: Session = Depends(get_db)):
    repo = get_completed_repo(repo_id, db)
    fp = repo.risk_fingerprint
    timeline = get_risk_timeline(repo_id, db).model_dump()
    ownership = get_ownership_risk(repo_id, db).model_dump()
    graph = get_risk_graph(repo_id, db).model_dump()
    fix_pri = get_fix_priority(repo_id, db).model_dump()["items"]
    contracts = get_contract_consistency(repo_id, db).model_dump()
    eval_res = get_evaluation(repo_id, db).model_dump()

    repo_dict = {"name": repo.name, "owner": repo.owner, "url": repo.url}
    fp_dict = {
        "overall_score": fp.overall_score,
        "overall_level": fp.overall_level,
        "confidence": fp.confidence,
        "dimensions": fp.dimensions,
        "summary": fp.summary,
    }

    if format == "json":
        return {
            "repository": repo_dict,
            "risk_fingerprint": fp_dict,
            "timeline": timeline,
            "ownership": ownership,
            "propagation_graph": graph,
            "fix_priorities": fix_pri,
            "contract_consistency": contracts,
            "evaluation": eval_res,
        }

    md = ReportGenerator.generate_markdown(
        repo_dict, fp_dict, timeline, ownership, graph, fix_pri, contracts, eval_res
    )
    return Response(
        content=md,
        media_type="text/markdown",
        headers={"Content-Disposition": f"attachment; filename=repo_intelligence_{repo.owner}_{repo.name}.md"},
    )
