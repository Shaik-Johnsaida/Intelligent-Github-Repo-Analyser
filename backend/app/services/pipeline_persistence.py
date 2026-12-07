from pathlib import Path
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


def build_file_signals(
    lang_data: dict,
    ast_data: dict,
    git_data: dict,
    test_data: dict,
    ownership_data: dict,
    graph_data: dict,
    fix_priorities: list[dict],
) -> list[dict]:
    """Builds compact per-file risk feature dictionaries for immutable snapshots."""
    source_files = lang_data.get("source_files", [])
    file_churn = git_data.get("file_churn", {})
    protected_set = set(test_data.get("protected_sources", []))
    unprotected_sample = set(test_data.get("unprotected_sources_sample", []))
    critical_modules = set(ownership_data.get("critical_concentrated_modules", []))
    module_top_share = {
        m["module_path"]: float(m.get("top_contributor_share", 0.0))
        for m in ownership_data.get("modules", [])
    }
    node_map = {n["path"]: n for n in graph_data.get("nodes", [])}
    fix_map = {it["target_path"]: float(it.get("risk_score", 0.0)) for it in fix_priorities}

    signals: list[dict] = []
    for f in source_files:
        path = f["path"]
        ast_info = ast_data.get(path, {})
        churn_info = file_churn.get(path, {})
        complexity = int(ast_info.get("cyclomatic_complexity", 1))
        tech_debt = float(ast_info.get("technical_debt_score", 0.0))
        commits = int(churn_info.get("commits", 0))
        bug_fixes = int(churn_info.get("defect_fixes", 0))
        has_test = path in protected_set or (
            bool(test_data.get("has_tests")) and path not in unprotected_sample and not protected_set
        )
        mod_name = Path(path).parent.as_posix()
        if mod_name == ".":
            mod_name = "root"
        top_owner_share = module_top_share.get(mod_name, 0.0)
        node_info = node_map.get(path, {})
        intrinsic_risk = float(node_info.get("risk_score", 0.0))
        dependents = int(node_info.get("direct_dependents_count", 0))

        fp_score = fix_map.get(path)
        if fp_score is None:
            is_concentrated = mod_name in critical_modules
            s_defect = min(30.0, bug_fixes * 10.0)
            s_debt = min(25.0, (complexity * 1.0) + (tech_debt * 0.2))
            s_churn = min(20.0, commits * 2.0)
            s_dep = min(15.0, dependents * 3.0)
            s_gap = (6.0 if not has_test else 0.0) + (4.0 if is_concentrated else 0.0)
            fp_score = round(min(100.0, s_defect + s_debt + s_churn + s_dep + s_gap), 1)

        signals.append({
            "path": path,
            "fix_priority_score": fp_score,
            "intrinsic_risk": intrinsic_risk,
            "complexity": complexity,
            "commit_count": commits,
            "bug_fix_count": bug_fixes,
            "has_test": has_test,
            "top_owner_share": round(top_owner_share, 1),
        })

    return signals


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


def _select_precomputed_paths(fix_priorities: list[dict], source_files: list[dict], limit: int = 100) -> list[str]:
    paths: list[str] = []
    seen: set[str] = set()
    for item in fix_priorities:
        p = item["target_path"]
        if p not in seen:
            seen.add(p)
            paths.append(p)
    for f in source_files:
        if len(paths) >= limit:
            break
        p = f["path"]
        if p not in seen:
            seen.add(p)
            paths.append(p)
    return paths[:limit]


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

    for target_path in _select_precomputed_paths(fix_priorities, lang_data.get("source_files", [])):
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
