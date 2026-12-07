from app.models.repository import Repository
from app.schemas.contract import ContractConsistencyResponse, EvaluationResponse
from app.schemas.prediction import FixPriorityResponse


def build_fix_priority_response(repo: Repository) -> FixPriorityResponse:
    items = []
    for it in repo.fix_priorities:
        ev = it.evidence or {}
        effort = ev.get("remediation_effort")
        if effort is None:
            effort = "HIGH" if it.risk_score >= 70 else ("MEDIUM" if it.risk_score >= 40 else "LOW")
        items.append({
            "rank": it.rank,
            "target_path": it.target_path,
            "priority": it.priority,
            "risk_score": it.risk_score,
            "post_remediation_score": ev.get("post_remediation_score", round(it.risk_score * 0.35, 1)),
            "risk_reduction_potential": ev.get("risk_reduction_potential", round(it.risk_score * 0.65, 1)),
            "risk_reduction_pct": ev.get("risk_reduction_pct", 65.0),
            "remediation_effort": effort,
            "ranking_rationale": ev.get("ranking_rationale", f"Ranked #{it.rank} based on synthesized defect risk and dependency impact."),
            "confidence": ev.get("confidence", "HIGH"),
            "evidence": ev,
            "contributing_signals": it.contributing_signals or {},
            "affected_components": it.affected_components or [],
            "recommended_investigation": it.recommended_investigation,
        })
    return FixPriorityResponse(repository_id=repo.id, items=items)


def build_contract_consistency_response(repo: Repository) -> ContractConsistencyResponse:
    findings = repo.contract_findings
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
                "severity": f.severity,
            }
            for f in findings
        ],
        coverage=(repo.stats or {}).get("contract_coverage"),
    )


def build_evaluation_response(repo: Repository) -> EvaluationResponse:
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
            conclusion=stored_eval.get("conclusion", ""),
        )

    return EvaluationResponse(
        repository_id=repo.id,
        is_experiment_valid=False,
        sample_size=0,
        positive_labels=0,
        negative_labels=0,
        ablation_results=[],
        conclusion="Evaluation dataset insufficient for cross-validation.",
    )
