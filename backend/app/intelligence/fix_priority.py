from app.intelligence.fix_priority_helpers import priority_level, score_component_fix_priority
from app.static_analysis.language_detector import LanguageDetector


class FixPriorityEngine:
    """
    Evidence-based remediation prioritization engine.
    Ranks source components using risk reduction potential, confidence, affected dependents, and remediation effort.
    """

    @staticmethod
    def _priority(score: float) -> str:
        return priority_level(score)

    @classmethod
    def prioritize(
        cls,
        files_list: list[dict],
        ast_data: dict,
        file_churn: dict,
        test_data: dict,
        ownership_data: dict,
        graph_data: dict,
    ) -> list[dict]:
        source_files = [
            f for f in files_list if f.get("is_source_code", LanguageDetector.is_source_code(f["path"]))
        ]
        unprotected_set = set(test_data.get("unprotected_sources_sample", []))
        critical_modules = set(ownership_data.get("critical_concentrated_modules", []))
        dependent_map = {n["path"]: n.get("direct_dependents_count", 0) for n in graph_data.get("nodes", [])}

        items: list[dict] = []
        for f in source_files:
            path = f["path"]
            scored = score_component_fix_priority(
                file_entry=f,
                ast_info=ast_data.get(path, {}),
                churn_info=file_churn.get(path, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0}),
                dependents=dependent_map.get(path, 0),
                is_unprotected=path in unprotected_set,
                critical_modules=critical_modules,
            )
            if scored is not None:
                items.append(scored)

        items.sort(key=lambda x: (x["risk_score"], x["risk_reduction_potential"]), reverse=True)
        return [{"rank": idx, **it} for idx, it in enumerate(items[:25], start=1)]
