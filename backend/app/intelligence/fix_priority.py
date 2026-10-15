from pathlib import Path
from app.static_analysis.language_detector import LanguageDetector

class FixPriorityEngine:
    """
    Evidence-based remediation prioritization engine.
    Ranks source components using risk reduction potential, confidence, affected dependents, and remediation effort.
    """

    @staticmethod
    def _priority(score: float) -> str:
        if score >= 70.0:
            return "CRITICAL"
        if score >= 50.0:
            return "HIGH"
        if score >= 30.0:
            return "MEDIUM"
        return "LOW"

    @classmethod
    def prioritize(
        cls,
        files_list: list[dict],
        ast_data: dict,
        file_churn: dict,
        test_data: dict,
        ownership_data: dict,
        graph_data: dict
    ) -> list[dict]:
        items = []

        # Filter: Exclusively source code files (P0.2)
        source_files = [f for f in files_list if f.get("is_source_code", LanguageDetector.is_source_code(f["path"]))]
        unprotected_set = set(test_data.get("unprotected_sources_sample", []))
        critical_modules = set(ownership_data.get("critical_concentrated_modules", []))

        # Build direct dependents lookup from propagation graph
        dependent_map = {n["path"]: n.get("direct_dependents_count", 0) for n in graph_data.get("nodes", [])}

        for f in source_files:
            path = f["path"]
            ast_info = ast_data.get(path, {})
            churn_info = file_churn.get(path, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})

            complexity = ast_info.get("cyclomatic_complexity", 1)
            tech_debt = ast_info.get("technical_debt_score", 0)
            loc = ast_info.get("loc", f.get("loc", 0))
            commits = churn_info.get("commits", 0)
            defects = churn_info.get("defect_fixes", 0)
            dependents = dependent_map.get(path, 0)
            is_unprotected = path in unprotected_set
            mod_name = Path(path).parent.as_posix()
            is_concentrated = (mod_name in critical_modules) or (mod_name == "." and "root" in critical_modules)

            # Signal 1: Defect Signal (0 - 30 pts)
            s_defect = min(30.0, defects * 10.0)
            # Signal 2: Technical Debt & Complexity (0 - 25 pts)
            s_debt = min(25.0, (complexity * 1.0) + (tech_debt * 0.2))
            # Signal 3: Change Volatility (0 - 20 pts)
            s_churn = min(20.0, commits * 2.0)
            # Signal 4: Dependency Impact on downstream components (0 - 15 pts)
            s_dep = min(15.0, dependents * 3.0)
            # Signal 5: Test & Ownership Gaps (0 - 10 pts)
            s_gap = (6.0 if is_unprotected else 0.0) + (4.0 if is_concentrated else 0.0)

            composite_score = round(min(100.0, s_defect + s_debt + s_churn + s_dep + s_gap), 1)

            # Skip trivial zero-risk files with low complexity and zero churn
            if composite_score < 15.0 and commits == 0 and complexity <= 2:
                continue

            # Remediation Effort estimation
            if loc > 400 or complexity > 25:
                effort = "HIGH"
            elif loc > 150 or complexity > 10:
                effort = "MEDIUM"
            else:
                effort = "LOW"

            # Risk reduction potential (P1.3): Positive reduction value with post-remediation score
            post_remediation_score = round(max(5.0, composite_score * (0.25 if is_unprotected else 0.4)), 1)
            risk_reduction_pts = round(composite_score - post_remediation_score, 1)
            risk_reduction_pct = round((risk_reduction_pts / max(composite_score, 1.0)) * 100, 1)

            # Explainable ranking rationale
            reasons = []
            if defects > 0:
                reasons.append(f"{defects} historical bug fixes")
            if complexity > 15:
                reasons.append(f"cyclomatic complexity {complexity}")
            if dependents > 0:
                reasons.append(f"{dependents} downstream dependents")
            if is_unprotected:
                reasons.append("unprotected by tests")
            if is_concentrated:
                reasons.append("single-contributor ownership silo")

            ranking_rationale = (
                f"Ranked based on {', '.join(reasons) if reasons else 'baseline maintenance score'}. "
                f"Remediation reduces risk from {composite_score} to {post_remediation_score} (+{risk_reduction_pts} pts / {risk_reduction_pct}% reduction)."
            )

            # Component-specific actionable recommendations (P1.3)
            recs = []
            if is_unprotected:
                recs.append(f"Author automated regression tests for '{Path(path).name}' (currently 0% test coverage; {dependents} downstream modules depend on its exports).")
            if complexity > 15:
                recs.append(f"Decompose complex control flow (cyclomatic complexity: {complexity}, {loc} LOC) into smaller single-responsibility helper functions.")
            if defects > 0:
                recs.append(f"Audit {defects} historical bug-fix patches in this file to verify boundary validations and prevent regression.")
            if is_concentrated:
                recs.append(f"Conduct knowledge transfer and peer review for module '{mod_name}' to dismantle single-contributor ownership silo.")
            if commits > 5:
                recs.append(f"Stabilize change cadence ({commits} historical revisions); require regression checks before future modifications.")
            if not recs:
                recs.append(f"Maintain routine test coverage and monitor interface changes across {dependents} downstream dependents.")

            items.append({
                "target_path": path,
                "priority": cls._priority(composite_score),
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
                    "loc": loc
                },
                "contributing_signals": {
                    "defect_risk": round(s_defect, 1),
                    "technical_debt": round(s_debt, 1),
                    "change_frequency": round(s_churn, 1),
                    "dependency_impact": round(s_dep, 1),
                    "protection_and_ownership_gaps": round(s_gap, 1)
                },
                "affected_components": [mod_name],
                "recommended_investigation": " ".join(recs)
            })

        # Sort descending by priority score and assign ranks
        items.sort(key=lambda x: (x["risk_score"], x["risk_reduction_potential"]), reverse=True)
        ranked_items = []
        for idx, it in enumerate(items[:25], start=1):
            ranked_items.append({
                "rank": idx,
                **it
            })

        return ranked_items
