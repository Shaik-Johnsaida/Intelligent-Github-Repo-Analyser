from pathlib import Path
from app.intelligence.change_impact_helpers import (
    build_impact_factors,
    classify_change_scope,
    find_co_change_couplings,
    find_structural_dependents,
    impact_risk_level,
)


class ChangeImpactEngine:
    """
    Estimates the risk and blast radius of modifying a specific target file.
    Distinct from Feature 5 (Propagation Graph): Feature 1 evaluates change-modification hazard,
    regression likelihood, and immediate co-change coupling for a specific proposed edit.
    """

    @staticmethod
    def predict_impact(
        target_file: str,
        file_churn: dict,
        co_changes: dict,
        ast_data: dict,
        test_info: dict,
        has_sufficient_history: bool,
    ) -> dict:
        clean_target = target_file.replace("\\", "/").strip()
        churn_info = file_churn.get(clean_target, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
        file_ast = ast_data.get(clean_target, {})
        commit_count = churn_info.get("commits", 0)
        defect_fixes = churn_info.get("defect_fixes", 0)
        complexity = file_ast.get("cyclomatic_complexity", 1)

        if not has_sufficient_history or commit_count < 2:
            return {
                "target_file": clean_target,
                "risk_score": 18.0,
                "risk_level": "LOW",
                "confidence": "INSUFFICIENT_EVIDENCE",
                "predicted_affected_files": [],
                "predicted_affected_modules": [],
                "estimated_change_scope": "ISOLATED",
                "historical_evidence": {
                    "commits_modifying_file": commit_count,
                    "historical_defect_fixes": defect_fixes,
                    "note": "Insufficient historical commit data (< 2 commits on file) for confident impact prediction.",
                },
                "contributing_factors": ["Sparse commit history for this component"],
                "explanation": "Prediction confidence is low due to insufficient historical change data. No cascading impact substantiated.",
            }

        couplings = find_co_change_couplings(clean_target, co_changes)
        top_coupled_files = [f for f, _ in couplings[:6]]
        top_coupled_modules = list({
            Path(f).parent.as_posix()
            for f in top_coupled_files
            if Path(f).parent.as_posix() != "."
        })
        structural_dependents = find_structural_dependents(clean_target, ast_data)
        affected_set = list(dict.fromkeys(top_coupled_files + structural_dependents[:4]))
        scope = classify_change_scope(len(affected_set))

        s_churn = min(25.0, (commit_count / 15.0) * 20.0)
        s_defect = min(30.0, defect_fixes * 8.0)
        s_complexity = min(20.0, (complexity / 20.0) * 20.0)
        is_protected = any(Path(clean_target).stem.lower() in t.lower() for t in test_info.get("test_files", []))
        s_test_penalty = 0.0 if is_protected else 15.0
        s_cascade = min(10.0, len(affected_set) * 2.0)

        total_risk = round(min(100.0, s_churn + s_defect + s_complexity + s_test_penalty + s_cascade), 1)
        level = impact_risk_level(total_risk)
        factors = build_impact_factors(s_churn, commit_count, defect_fixes, complexity, is_protected, len(affected_set))

        return {
            "target_file": clean_target,
            "risk_score": total_risk,
            "risk_level": level,
            "confidence": "HIGH" if commit_count >= 8 else "MEDIUM",
            "predicted_affected_files": affected_set,
            "predicted_affected_modules": top_coupled_modules,
            "estimated_change_scope": scope,
            "historical_evidence": {
                "total_commits": commit_count,
                "lines_added": churn_info.get("added", 0),
                "lines_deleted": churn_info.get("deleted", 0),
                "defect_fixes": defect_fixes,
                "cyclomatic_complexity": complexity,
                "co_change_partners": len(couplings),
                "structural_dependents": len(structural_dependents),
                "test_protected": is_protected,
            },
            "contributing_factors": factors,
            "explanation": (
                f"Modifying '{clean_target}' exhibits {level} risk ({total_risk}/100) with {scope.lower()} change scope. "
                f"Evidence indicates {len(affected_set)} potentially affected components requiring regression testing."
            ),
        }
