from pathlib import Path

class FixPriorityEngine:
    """Prioritizes files and components for remediation using multi-signal evidence fusion."""

    @staticmethod
    def _priority(score: float) -> str:
        if score >= 75:
            return "CRITICAL"
        if score >= 50:
            return "HIGH"
        if score >= 30:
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

        unprotected_set = set(test_data.get("unprotected_sources_sample", []))
        critical_modules = set(ownership_data.get("critical_concentrated_modules", []))

        # Build node dependent counts map
        dependent_map = {n["path"]: n["direct_dependents_count"] for n in graph_data.get("nodes", [])}

        for f in files_list:
            path = f["path"]
            if path.endswith((".md", ".json", ".lock", ".png", ".jpg", ".svg", ".ico", ".yml", ".yaml")):
                continue

            ast_info = ast_data.get(path, {})
            churn_info = file_churn.get(path, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})

            complexity = ast_info.get("cyclomatic_complexity", 1)
            tech_debt = ast_info.get("technical_debt_score", 0)
            commits = churn_info["commits"]
            defects = churn_info["defect_fixes"]
            dependents = dependent_map.get(path, 0)
            is_unprotected = path in unprotected_set
            mod_name = Path(path).parent.as_posix()
            is_concentrated = (mod_name in critical_modules) or (mod_name == "." and "root" in critical_modules)

            # Signal 1: Defect Signal (0 - 25)
            s_defect = min(25.0, defects * 12.0)
            # Signal 2: Technical Debt & Complexity (0 - 25)
            s_debt = min(25.0, (complexity * 1.2) + (tech_debt * 0.2))
            # Signal 3: Change Volatility (0 - 20)
            s_churn = min(20.0, commits * 2.0)
            # Signal 4: Dependency Impact & Blast Radius (0 - 15)
            s_dep = min(15.0, dependents * 3.0)
            # Signal 5: Test & Ownership Gaps (0 - 15)
            s_gap = (10.0 if is_unprotected else 0.0) + (5.0 if is_concentrated else 0.0)

            composite_score = round(min(100.0, s_defect + s_debt + s_churn + s_dep + s_gap), 1)

            # Skip trivial zero-risk files if there are enough items
            if composite_score < 15.0 and commits == 0 and complexity <= 2:
                continue

            # Build explainable contributing signals
            contributing = {
                "defect_risk": round(s_defect, 1),
                "technical_debt": round(s_debt, 1),
                "change_frequency": round(s_churn, 1),
                "dependency_impact": round(s_dep, 1),
                "protection_and_ownership_gaps": round(s_gap, 1)
            }

            # Evidence points
            evidence = {
                "commits_count": commits,
                "defect_fixes_count": defects,
                "cyclomatic_complexity": complexity,
                "technical_debt_score": tech_debt,
                "direct_dependents": dependents,
                "unprotected_by_tests": is_unprotected,
                "concentrated_module_ownership": is_concentrated
            }

            # Recommended developer investigation
            recs = []
            if defects > 0:
                recs.append("Review historical defect patterns to identify recurring failure modes.")
            if complexity > 15:
                recs.append("Investigate refactoring high-cyclomatic branching logic.")
            if is_unprotected:
                recs.append("Add unit test fixtures to protect against regression risk.")
            if is_concentrated:
                recs.append("Distribute code review and knowledge sharing to eliminate single-author dependency.")
            if not recs:
                recs.append("Perform routine audit of module interfaces and dependencies.")

            items.append({
                "target_path": path,
                "priority": cls._priority(composite_score),
                "risk_score": composite_score,
                "evidence": evidence,
                "contributing_signals": contributing,
                "affected_components": [Path(path).parent.as_posix()],
                "recommended_investigation": " ".join(recs)
            })

        # Sort descending by priority score and assign ranks
        items.sort(key=lambda x: x["risk_score"], reverse=True)
        ranked_items = []
        for idx, it in enumerate(items[:25], start=1):
            ranked_items.append({
                "rank": idx,
                **it
            })

        return ranked_items
