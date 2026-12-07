from pathlib import Path
from app.intelligence.fix_priority_formatters import build_rationale_and_recommendations

__all__ = [
    "priority_level",
    "estimate_remediation_effort",
    "build_rationale_and_recommendations",
    "score_component_fix_priority",
]


def priority_level(score: float) -> str:
    if score >= 70.0:
        return "CRITICAL"
    if score >= 50.0:
        return "HIGH"
    if score >= 30.0:
        return "MEDIUM"
    return "LOW"


def estimate_remediation_effort(loc: int, complexity: int) -> str:
    if loc > 400 or complexity > 25:
        return "HIGH"
    if loc > 150 or complexity > 10:
        return "MEDIUM"
    return "LOW"


def score_component_fix_priority(
    file_entry: dict,
    ast_info: dict,
    churn_info: dict,
    dependents: int,
    is_unprotected: bool,
    critical_modules: set[str],
) -> dict | None:
    path = file_entry["path"]
    complexity = ast_info.get("cyclomatic_complexity", 1)
    tech_debt = ast_info.get("technical_debt_score", 0)
    loc = ast_info.get("loc", file_entry.get("loc", 0))
    commits = churn_info.get("commits", 0)
    defects = churn_info.get("defect_fixes", 0)
    mod_name = Path(path).parent.as_posix()
    is_concentrated = (mod_name in critical_modules) or (mod_name == "." and "root" in critical_modules)

    s_defect = min(30.0, defects * 10.0)
    s_debt = min(25.0, (complexity * 1.0) + (tech_debt * 0.2))
    s_churn = min(20.0, commits * 2.0)
    s_dep = min(15.0, dependents * 3.0)
    s_gap = (6.0 if is_unprotected else 0.0) + (4.0 if is_concentrated else 0.0)
    composite_score = round(min(100.0, s_defect + s_debt + s_churn + s_dep + s_gap), 1)

    if composite_score < 30.0 and not is_unprotected and complexity <= 15:
        return None

    effort = estimate_remediation_effort(loc, complexity)
    post_remediation_score = round(max(5.0, composite_score * (0.25 if is_unprotected else 0.4)), 1)
    risk_reduction_pts = round(composite_score - post_remediation_score, 1)
    risk_reduction_pct = round((risk_reduction_pts / max(composite_score, 1.0)) * 100, 1)

    ranking_rationale, recommendation = build_rationale_and_recommendations(
        path, mod_name, loc, complexity, commits, defects, dependents,
        is_unprotected, is_concentrated, composite_score, post_remediation_score,
        risk_reduction_pts, risk_reduction_pct,
    )

    return {
        "target_path": path,
        "priority": priority_level(composite_score),
        "risk_score": composite_score,
        "post_remediation_score": post_remediation_score,
        "risk_reduction_potential": risk_reduction_pts,
        "risk_reduction_pct": risk_reduction_pct,
        "remediation_effort": effort,
        "confidence": "HIGH" if commits >= 5 else "MEDIUM",
        "ranking_rationale": ranking_rationale,
        "evidence": {
            "commits_count": commits,
            "defect_fixes_count": defects,
            "cyclomatic_complexity": complexity,
            "technical_debt_score": tech_debt,
            "direct_dependents": dependents,
            "unprotected_by_tests": is_unprotected,
            "concentrated_module_ownership": is_concentrated,
            "loc": loc,
        },
        "contributing_signals": {
            "defect_risk": round(s_defect, 1),
            "technical_debt": round(s_debt, 1),
            "change_frequency": round(s_churn, 1),
            "dependency_impact": round(s_dep, 1),
            "protection_and_ownership_gaps": round(s_gap, 1),
        },
        "affected_components": [mod_name],
        "recommended_investigation": recommendation,
    }
