from sqlalchemy.orm import Session

from app.intelligence.change_impact import ChangeImpactEngine
from app.models.contributor import ContributorRecord
from app.models.findings import (
    ChangeImpactRecord,
    ContractFindingRecord,
    FixPriorityRecord,
    PropagationGraphRecord,
    RiskFingerprintRecord,
    RiskTimelineRecord,
)
from app.models.repository import Repository
from app.services.comparison import save_snapshot_and_prune
from app.services.pipeline_signal_builders import build_file_signals, select_precomputed_paths


def clear_previous_findings(db: Session, repo_id: int) -> None:
    for model_cls in (
        RiskFingerprintRecord,
        RiskTimelineRecord,
        PropagationGraphRecord,
        FixPriorityRecord,
        ContractFindingRecord,
        ContributorRecord,
        ChangeImpactRecord,
    ):
        db.query(model_cls).filter(model_cls.repo_id == repo_id).delete()


def persist_analysis_results(
    db: Session,
    repo: Repository,
    commit_sha: str,
    lang_data: dict,
    git_data: dict,
    dep_data: dict,
    test_data: dict,
    ownership_data: dict,
    graph_data: dict,
    contract_data: dict,
    fingerprint: dict,
    timeline_data: dict,
    fix_priorities: list[dict],
    ast_data: dict,
    ablation_data: dict,
) -> None:
    """Stores summary stats, all 7 feature record tables, and an immutable snapshot."""
    repo.stats = {
        "commit_sha": commit_sha,
        "total_files": lang_data.get("total_files", 0),
        "source_files_count": lang_data.get("source_files_count", 0),
        "total_loc": lang_data.get("total_loc", 0),
        "source_loc": lang_data.get("source_loc", 0),
        "primary_language": lang_data.get("primary_language", "Unknown"),
        "language_percentages": lang_data.get("language_percentages", {}),
        "total_commits": git_data.get("total_commits", 0),
        "total_dependencies": dep_data.get("total_dependencies", 0),
        "has_tests": test_data.get("has_tests", False),
        "test_protection_ratio": test_data.get("protection_ratio", 0.0),
        "total_contributors": len(ownership_data.get("contributors_summary", [])),
        "contract_findings_count": contract_data.get("total_findings", 0),
        "contract_coverage": contract_data.get("coverage", {}),
        "ablation": ablation_data,
        "ownership": ownership_data,
    }

    clear_previous_findings(db, repo.id)

    db.add(RiskFingerprintRecord(
        repo_id=repo.id,
        overall_score=fingerprint["overall_score"],
        overall_level=fingerprint["overall_level"],
        confidence=fingerprint["confidence"],
        dimensions=fingerprint["dimensions"],
        summary=fingerprint["summary"],
    ))

    for pt in timeline_data.get("timeline", []):
        db.add(RiskTimelineRecord(
            repo_id=repo.id,
            period=pt["period"],
            commit_hash=pt.get("commit_hash"),
            risk_score=pt["risk_score"],
            risk_delta=pt.get("risk_delta", 0.0),
            contributing_events=pt.get("contributing_events", []),
            root_cause_analysis=pt.get("root_cause_analysis", []),
            recorded_at=pt["recorded_at"],
        ))

    db.add(PropagationGraphRecord(
        repo_id=repo.id,
        nodes=graph_data.get("nodes", []),
        edges=graph_data.get("edges", []),
        blast_radius_summary=graph_data.get("blast_radius_summary", []),
    ))

    for item in fix_priorities:
        evidence_enriched = {
            **item.get("evidence", {}),
            "post_remediation_score": item.get("post_remediation_score"),
            "risk_reduction_potential": item.get("risk_reduction_potential"),
            "risk_reduction_pct": item.get("risk_reduction_pct"),
            "remediation_effort": item.get("remediation_effort"),
            "ranking_rationale": item.get("ranking_rationale"),
            "confidence": item.get("confidence"),
        }
        db.add(FixPriorityRecord(
            repo_id=repo.id,
            rank=item["rank"],
            target_path=item["target_path"],
            priority=item["priority"],
            risk_score=item["risk_score"],
            evidence=evidence_enriched,
            contributing_signals=item["contributing_signals"],
            affected_components=item["affected_components"],
            recommended_investigation=item["recommended_investigation"],
        ))

    for finding in contract_data.get("findings", []):
        db.add(ContractFindingRecord(
            repo_id=repo.id,
            finding_type=finding["finding_type"],
            artifact_a=finding["artifact_a"],
            artifact_b=finding["artifact_b"],
            conflict=finding["conflict"],
            evidence=finding["evidence"],
            severity=finding.get("severity", "MEDIUM"),
        ))

    for c in ownership_data.get("contributors_summary", []):
        db.add(ContributorRecord(
            repo_id=repo.id,
            name=c["name"],
            email=None,
            commit_count=c["commit_count"],
            lines_added=c["lines_added"],
            lines_deleted=c["lines_deleted"],
            ownership_percentage=c["commit_percentage"],
            evidence={"commits": c["commit_count"], "contributor_id": c.get("contributor_id")},
        ))

    for target_path in select_precomputed_paths(fix_priorities, lang_data.get("source_files", [])):
        pred = ChangeImpactEngine.predict_impact(
            target_path,
            git_data.get("file_churn", {}),
            git_data.get("co_change_counts", {}),
            ast_data,
            test_data,
            git_data.get("has_sufficient_history", False),
        )
        db.add(ChangeImpactRecord(
            repo_id=repo.id,
            target_file=pred["target_file"],
            risk_score=pred["risk_score"],
            risk_level=pred["risk_level"],
            confidence=pred["confidence"],
            predicted_affected_files=pred["predicted_affected_files"],
            predicted_affected_modules=pred["predicted_affected_modules"],
            estimated_change_scope=pred["estimated_change_scope"],
            historical_evidence=pred["historical_evidence"],
            contributing_factors=pred["contributing_factors"],
            explanation=pred["explanation"],
        ))

    file_signals = build_file_signals(
        lang_data, ast_data, git_data, test_data, ownership_data, graph_data, fix_priorities
    )
    save_snapshot_and_prune(
        db=db,
        repo_id=repo.id,
        commit_sha=commit_sha,
        fingerprint=fingerprint,
        file_signals=file_signals,
        fix_priorities=fix_priorities,
        contract_data=contract_data,
        ownership_data=ownership_data,
        lang_data=lang_data,
        git_data=git_data,
    )
    db.commit()
