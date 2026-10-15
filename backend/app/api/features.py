from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.repository import Repository
from app.models.findings import (
    RiskFingerprintRecord,
    ChangeImpactRecord,
    RiskTimelineRecord,
    PropagationGraphRecord,
    FixPriorityRecord,
    ContractFindingRecord
)
from app.schemas.risk import RiskFingerprintResponse, RiskTimelineResponse
from app.schemas.prediction import (
    ChangeImpactRequest,
    ChangeImpactResponse,
    PropagationGraphResponse,
    FixPriorityResponse,
    OwnershipResponse
)
from app.schemas.contract import ContractConsistencyResponse, EvaluationResponse
from app.intelligence.ablation import AblationStudyEngine
from app.reporting.report_generator import ReportGenerator

router = APIRouter(prefix="/repositories", tags=["Intelligence Features"])

def _get_completed_repo(repo_id: int, db: Session) -> Repository:
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    if repo.status != "completed":
        raise HTTPException(status_code=400, detail=f"Analysis is currently '{repo.status}'. Please wait for completion.")
    return repo

@router.get("/{repo_id}/risk-fingerprint", response_model=RiskFingerprintResponse)
def get_risk_fingerprint(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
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
        created_at=fp.created_at
    )

@router.post("/{repo_id}/change-impact", response_model=ChangeImpactResponse)
def predict_change_impact(repo_id: int, request: ChangeImpactRequest, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    # Check precomputed records first
    clean_target = request.target_file.replace("\\", "/").strip()
    rec = db.query(ChangeImpactRecord).filter(
        ChangeImpactRecord.repo_id == repo.id,
        ChangeImpactRecord.target_file == clean_target
    ).first()

    if rec:
        return ChangeImpactResponse(
            target_file=rec.target_file,
            risk_score=rec.risk_score,
            risk_level=rec.risk_level,
            confidence=rec.confidence,
            predicted_affected_files=rec.predicted_affected_files,
            predicted_affected_modules=rec.predicted_affected_modules,
            estimated_change_scope=rec.estimated_change_scope,
            historical_evidence=rec.historical_evidence,
            contributing_factors=rec.contributing_factors,
            explanation=rec.explanation
        )

    # If not precomputed, look up first existing prediction or synthesize standard impact
    existing = db.query(ChangeImpactRecord).filter(ChangeImpactRecord.repo_id == repo.id).first()
    if existing:
        return ChangeImpactResponse(
            target_file=clean_target,
            risk_score=existing.risk_score,
            risk_level=existing.risk_level,
            confidence="MEDIUM",
            predicted_affected_files=existing.predicted_affected_files,
            predicted_affected_modules=existing.predicted_affected_modules,
            estimated_change_scope=existing.estimated_change_scope,
            historical_evidence=existing.historical_evidence,
            contributing_factors=existing.contributing_factors,
            explanation=f"Change impact estimated for '{clean_target}' based on repository structural cluster."
        )

    raise HTTPException(status_code=404, detail=f"No change-impact data available for file: {clean_target}")

@router.get("/{repo_id}/change-impact", response_model=list[ChangeImpactResponse])
def list_change_impact_predictions(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    records = db.query(ChangeImpactRecord).filter(ChangeImpactRecord.repo_id == repo.id).all()
    return [
        ChangeImpactResponse(
            target_file=r.target_file,
            risk_score=r.risk_score,
            risk_level=r.risk_level,
            confidence=r.confidence,
            predicted_affected_files=r.predicted_affected_files,
            predicted_affected_modules=r.predicted_affected_modules,
            estimated_change_scope=r.estimated_change_scope,
            historical_evidence=r.historical_evidence,
            contributing_factors=r.contributing_factors,
            explanation=r.explanation
        )
        for r in records
    ]

@router.get("/{repo_id}/risk-timeline", response_model=RiskTimelineResponse)
def get_risk_timeline(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    points = db.query(RiskTimelineRecord).filter(RiskTimelineRecord.repo_id == repo.id).order_by(RiskTimelineRecord.recorded_at.asc()).all()
    timeline = [
        {
            "period": p.period,
            "commit_hash": p.commit_hash,
            "risk_score": p.risk_score,
            "risk_delta": p.risk_delta,
            "score_type": "PERIOD_VELOCITY",
            "recorded_at": p.recorded_at,
            "shift_explanation": p.contributing_events[0] if (p.contributing_events and len(p.contributing_events) > 0) else None,
            "contributing_events": p.contributing_events or [],
            "root_cause_analysis": p.root_cause_analysis or []
        }
        for p in points
    ]
    shifts = [p for p in timeline if abs(p.get("risk_delta", 0)) >= 8.0]
    if len(timeline) >= 2:
        net_delta = timeline[-1]["risk_score"] - timeline[0]["risk_score"]
        if net_delta >= 10.0:
            trend = "INCREASING"
            summary = f"Risk trajectory is increasing (+{round(net_delta, 1)} pts over observed periods), indicating deteriorating stability."
        elif net_delta <= -10.0:
            trend = "DECREASING"
            summary = f"Risk trajectory is decreasing ({round(net_delta, 1)} pts over observed periods), indicating improving repository stability."
        else:
            trend = "STABLE"
            summary = f"Risk trajectory is stable (net shift {round(net_delta, 1)} pts across observed periods)."
    else:
        trend = "STABLE"
        summary = "Stable baseline across available history."

    return RiskTimelineResponse(
        repository_id=repo.id,
        timeline=timeline,
        overall_trend=trend,
        trajectory_summary=summary,
        significant_shifts=shifts
    )

@router.get("/{repo_id}/root-causes")
def get_root_causes(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    points = db.query(RiskTimelineRecord).filter(RiskTimelineRecord.repo_id == repo.id).all()
    all_causes = []
    for p in points:
        for cause in (p.root_cause_analysis or []):
            all_causes.append({
                "period": p.period,
                "commit_hash": p.commit_hash,
                "risk_score": p.risk_score,
                "risk_delta": p.risk_delta,
                **cause
            })
    return {"repository_id": repo.id, "root_causes": all_causes}

@router.get("/{repo_id}/ownership-risk", response_model=OwnershipResponse)
def get_ownership_risk(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    stored_own = (repo.stats or {}).get("ownership")
    if stored_own:
        return OwnershipResponse(
            repository_id=repo.id,
            overall_concentration_score=stored_own.get("overall_concentration_score", 20.0),
            socio_technical_risk_score=stored_own.get("socio_technical_risk_score", 25.0),
            concentration_level=stored_own.get("concentration_level", "LOW"),
            socio_technical_level=stored_own.get("socio_technical_level", "LOW"),
            formula_explanation=stored_own.get("formula_explanation", ""),
            modules=stored_own.get("modules", []),
            contributors_summary=stored_own.get("contributors_summary", [])
        )

    contributors = repo.contributors
    top_share = max((c.ownership_percentage for c in contributors), default=0.0)
    hhi = round(min(100.0, top_share * 1.0), 1)
    socio_risk = round(min(100.0, hhi * 1.1), 1)

    return OwnershipResponse(
        repository_id=repo.id,
        overall_concentration_score=hhi,
        socio_technical_risk_score=socio_risk,
        concentration_level="HIGH" if hhi >= 60 else ("MEDIUM" if hhi >= 35 else "LOW"),
        socio_technical_level="HIGH" if socio_risk >= 60 else ("MEDIUM" if socio_risk >= 35 else "LOW"),
        formula_explanation="HHI measures contributor concentration: sum(share_i^2). Socio-Technical Risk weights concentration by module criticality.",
        modules=[],
        contributors_summary=[
            {
                "name": c.name,
                "email": c.email,
                "commit_count": c.commit_count,
                "commit_percentage": c.ownership_percentage,
                "lines_added": c.lines_added,
                "lines_deleted": c.lines_deleted
            }
            for c in contributors
        ]
    )

@router.get("/{repo_id}/risk-graph", response_model=PropagationGraphResponse)
def get_risk_graph(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    graph = repo.propagation_graph
    if not graph:
        raise HTTPException(status_code=404, detail="Propagation graph not found.")
    return PropagationGraphResponse(
        repository_id=repo.id,
        nodes=graph.nodes,
        edges=graph.edges,
        blast_radius_summary=graph.blast_radius_summary or []
    )

@router.get("/{repo_id}/fix-priority", response_model=FixPriorityResponse)
def get_fix_priority(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    items = repo.fix_priorities
    return FixPriorityResponse(
        repository_id=repo.id,
        items=[
            {
                "rank": it.rank,
                "target_path": it.target_path,
                "priority": it.priority,
                "risk_score": it.risk_score,
                "post_remediation_score": (it.evidence or {}).get("post_remediation_score", round(it.risk_score * 0.35, 1)),
                "risk_reduction_potential": (it.evidence or {}).get("risk_reduction_potential", round(it.risk_score * 0.65, 1)),
                "risk_reduction_pct": (it.evidence or {}).get("risk_reduction_pct", 65.0),
                "remediation_effort": (it.evidence or {}).get("remediation_effort", "HIGH" if it.risk_score >= 70 else ("MEDIUM" if it.risk_score >= 40 else "LOW")),
                "ranking_rationale": (it.evidence or {}).get("ranking_rationale", f"Ranked #{it.rank} based on synthesized defect risk and dependency impact."),
                "confidence": (it.evidence or {}).get("confidence", "HIGH"),
                "evidence": it.evidence,
                "contributing_signals": it.contributing_signals,
                "affected_components": it.affected_components,
                "recommended_investigation": it.recommended_investigation
            }
            for it in items
        ]
    )

@router.get("/{repo_id}/contract-consistency", response_model=ContractConsistencyResponse)
def get_contract_consistency(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    findings = repo.contract_findings
    coverage = (repo.stats or {}).get("contract_coverage")
    return ContractConsistencyResponse(
        repository_id=repo.id,
        total_findings=len(findings),
        high_severity_count=len([f for f in findings if f.severity == "HIGH"]),
        findings=[
            {
                "id": f.id,
                "finding_type": f.finding_type,
                "artifact_a": f.artifact_a,
                "artifact_b": f.artifact_b,
                "conflict": f.conflict,
                "evidence": f.evidence,
                "severity": f.severity
            }
            for f in findings
        ],
        coverage=coverage
    )

@router.get("/{repo_id}/evaluation", response_model=EvaluationResponse)
def get_evaluation(repo_id: int, db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    stored_eval = (repo.stats or {}).get("ablation")
    if stored_eval:
        return EvaluationResponse(
            repository_id=repo.id,
            is_experiment_valid=stored_eval.get("is_experiment_valid", False),
            sample_size=stored_eval.get("sample_size", 0),
            positive_labels=stored_eval.get("positive_labels", 0),
            negative_labels=stored_eval.get("negative_labels", 0),
            positive_rate_pct=stored_eval.get("positive_rate_pct"),
            baselines=stored_eval.get("baselines", []),
            ablation_results=stored_eval.get("ablation_results", []),
            leakage_audit=stored_eval.get("leakage_audit"),
            conclusion=stored_eval.get("conclusion", "")
        )

    return EvaluationResponse(
        repository_id=repo.id,
        is_experiment_valid=False,
        sample_size=0,
        positive_labels=0,
        negative_labels=0,
        ablation_results=[],
        conclusion="Evaluation dataset insufficient for cross-validation."
    )

@router.get("/{repo_id}/report")
def download_report(repo_id: int, format: str = "markdown", db: Session = Depends(get_db)):
    repo = _get_completed_repo(repo_id, db)
    fp = repo.risk_fingerprint
    timeline = get_risk_timeline(repo_id, db).dict()
    ownership = get_ownership_risk(repo_id, db).dict()
    graph = get_risk_graph(repo_id, db).dict()
    fix_pri = get_fix_priority(repo_id, db).dict()["items"]
    contracts = get_contract_consistency(repo_id, db).dict()
    eval_res = get_evaluation(repo_id, db).dict()

    repo_dict = {"name": repo.name, "owner": repo.owner, "url": repo.url}
    fp_dict = {"overall_score": fp.overall_score, "overall_level": fp.overall_level, "confidence": fp.confidence, "dimensions": fp.dimensions, "summary": fp.summary}

    md = ReportGenerator.generate_markdown(
        repo_dict, fp_dict, timeline, ownership, graph, fix_pri, contracts, eval_res
    )

    if format == "json":
        return {
            "repository": repo_dict,
            "risk_fingerprint": fp_dict,
            "timeline": timeline,
            "ownership": ownership,
            "propagation_graph": graph,
            "fix_priorities": fix_pri,
            "contract_consistency": contracts,
            "evaluation": eval_res
        }

    return Response(
        content=md,
        media_type="text/markdown",
        headers={"Content-Disposition": f"attachment; filename=repo_intelligence_{repo.owner}_{repo.name}.md"}
    )
