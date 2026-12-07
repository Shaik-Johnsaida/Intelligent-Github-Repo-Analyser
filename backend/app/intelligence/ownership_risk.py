from app.intelligence.ownership_helpers import (
    build_contributors_summary,
    evaluate_module_concentration,
    group_module_modifications,
    safe_display_name,
    short_hash,
)

# Re-exported for backwards compatibility with callers/tests
_short_hash = short_hash
_safe_display_name = safe_display_name


class OwnershipRiskEngine:
    """
    Evaluates module ownership and socio-technical risk.
    Explicitly distinguishes between:
      1. Ownership Concentration (HHI): Mathematical measure of contributor distribution.
      2. Socio-Technical Risk: Hazard score weighting concentration by module criticality.
    """

    @staticmethod
    def _level(score: float) -> str:
        if score >= 75.0:
            return "CRITICAL"
        if score >= 50.0:
            return "HIGH"
        if score >= 25.0:
            return "MEDIUM"
        return "LOW"

    @classmethod
    def analyze_ownership(
        cls,
        author_file_mods: dict,
        author_stats: dict,
        file_churn: dict,
        ast_data: dict,
    ) -> dict:
        module_author_mods, module_total_mods = group_module_modifications(author_file_mods)

        modules_analysis: list[dict] = []
        critical_concentrated: list[str] = []
        all_hhi_scores: list[float] = []

        for mod_name, author_counts in module_author_mods.items():
            total = module_total_mods[mod_name]
            if total == 0:
                continue
            mod_entry = evaluate_module_concentration(
                mod_name, author_counts, total, author_stats, file_churn, ast_data
            )
            modules_analysis.append(mod_entry)
            all_hhi_scores.append(mod_entry["module_hhi"])
            if mod_entry["knowledge_concentration_risk"] in ("HIGH", "CRITICAL"):
                critical_concentrated.append(mod_name)

        avg_hhi = (sum(all_hhi_scores) / max(len(all_hhi_scores), 1)) if all_hhi_scores else 20.0
        overall_concentration_hhi = round(min(100.0, avg_hhi), 1)
        crit_ratio = len(critical_concentrated) / max(len(modules_analysis), 1)
        socio_technical_risk = round(min(100.0, (overall_concentration_hhi * 0.5) + (crit_ratio * 50.0)), 1)

        return {
            "overall_concentration_score": overall_concentration_hhi,
            "socio_technical_risk_score": socio_technical_risk,
            "concentration_level": cls._level(overall_concentration_hhi),
            "socio_technical_level": cls._level(socio_technical_risk),
            "critical_concentrated_modules": critical_concentrated,
            "modules": modules_analysis,
            "contributors_summary": build_contributors_summary(author_stats),
            "formula_explanation": (
                "Ownership Concentration (HHI) measures pure distribution: sum(share_i^2). "
                "Socio-Technical Risk = (HHI * 0.5) + (critical_silos/total_modules * 50), "
                "weighting concentration by the operational criticality of affected modules."
            ),
        }
