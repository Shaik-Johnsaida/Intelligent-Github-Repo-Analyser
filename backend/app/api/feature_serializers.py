from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.feature_table_serializers import (
    build_contract_consistency_response,
    build_evaluation_response,
    build_fix_priority_response,
)
from app.api.ownership_serializer import (
    build_ownership_response,
    sanitize_contributors_summary,
)
from app.models.findings import ChangeImpactRecord, RiskTimelineRecord
from app.models.repository import Repository
from app.schemas.prediction import ChangeImpactResponse
from app.schemas.risk import RiskTimelineResponse

__all__ = [
    "get_completed_repo",
    "sanitize_contributors_summary",
    "serialize_change_impact",
    "build_timeline_response",
    "build_ownership_response",
    "build_fix_priority_response",
    "build_contract_consistency_response",
    "build_evaluation_response",
]


def get_completed_repo(repo_id: int, db: Session) -> Repository:
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    if repo.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis is currently '{repo.status}'. Please wait for completion.",
        )
    return repo


def serialize_change_impact(record: ChangeImpactRecord) -> ChangeImpactResponse:
    return ChangeImpactResponse(
        target_file=record.target_file,
        risk_score=record.risk_score,
        risk_level=record.risk_level,
        confidence=record.confidence,
        predicted_affected_files=record.predicted_affected_files,
        predicted_affected_modules=record.predicted_affected_modules,
        estimated_change_scope=record.estimated_change_scope,
        historical_evidence=record.historical_evidence,
        contributing_factors=record.contributing_factors,
        explanation=record.explanation,
    )


def build_timeline_response(repo: Repository, points: list[RiskTimelineRecord]) -> RiskTimelineResponse:
    timeline = [
        {
            "period": p.period,
            "commit_hash": p.commit_hash,
            "risk_score": p.risk_score,
            "risk_delta": p.risk_delta,
            "score_type": "PERIOD_VELOCITY",
            "recorded_at": p.recorded_at,
            "shift_explanation": p.contributing_events[0] if p.contributing_events else None,
            "contributing_events": p.contributing_events or [],
            "root_cause_analysis": p.root_cause_analysis or [],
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
        significant_shifts=shifts,
    )
