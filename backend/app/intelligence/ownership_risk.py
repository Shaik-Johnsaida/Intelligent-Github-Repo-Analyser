from collections import defaultdict
from pathlib import Path
from app.static_analysis.language_detector import LanguageDetector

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
        ast_data: dict
    ) -> dict:
        # Group file modifications into modules (strictly executable source code, P0.2)
        module_author_mods = defaultdict(lambda: defaultdict(int))
        module_total_mods = defaultdict(int)

        for author_email, file_counts in author_file_mods.items():
            for file_path, count in file_counts.items():
                if not LanguageDetector.is_source_code(file_path):
                    continue

                mod_name = Path(file_path).parent.as_posix()
                if mod_name == ".":
                    mod_name = "root"
                module_author_mods[mod_name][author_email] += count
                module_total_mods[mod_name] += count

        modules_analysis = []
        critical_concentrated = []
        all_hhi_scores = []

        for mod_name, author_counts in module_author_mods.items():
            total = module_total_mods[mod_name]
            if total == 0:
                continue

            # Compute author shares
            shares = {
                author_stats.get(email, {}).get("name", email): round((cnt / total) * 100, 1)
                for email, cnt in author_counts.items()
            }
            top_author = max(shares, key=shares.get)
            top_share = shares[top_author]

            # Herfindahl-Hirschman Index (HHI) for module concentration: sum of (share/100)^2 * 100
            hhi = sum((s / 100.0) ** 2 for s in shares.values()) * 100.0
            all_hhi_scores.append(hhi)

            # Determine module criticality based on source LOC, churn, and complexity
            mod_files = [f for f in ast_data.keys() if Path(f).parent.as_posix() == (mod_name if mod_name != "root" else ".") and LanguageDetector.is_source_code(f)]
            mod_complexity = sum(ast_data[f].get("cyclomatic_complexity", 1) for f in mod_files)
            mod_churn = sum(file_churn.get(f, {}).get("commits", 0) for f in mod_files)

            if mod_complexity > 30 or mod_churn > 20:
                criticality = "CRITICAL"
                crit_multiplier = 1.3
            elif mod_complexity > 15 or mod_churn > 10:
                criticality = "HIGH"
                crit_multiplier = 1.15
            elif mod_churn > 5:
                criticality = "MEDIUM"
                crit_multiplier = 1.0
            else:
                criticality = "LOW"
                crit_multiplier = 0.8

            # Knowledge Concentration Risk for this module
            if top_share >= 75.0 and criticality in ("HIGH", "CRITICAL"):
                concentration_risk = "CRITICAL"
                critical_concentrated.append(mod_name)
            elif top_share >= 60.0 and criticality in ("HIGH", "CRITICAL", "MEDIUM"):
                concentration_risk = "HIGH"
                critical_concentrated.append(mod_name)
            elif top_share >= 50.0:
                concentration_risk = "MEDIUM"
            else:
                concentration_risk = "LOW"

            evidence = [
                f"Primary contributor ({top_author}) holds {top_share}% of modification history.",
                f"Module criticality is {criticality} (complexity: {mod_complexity}, revisions: {mod_churn}).",
                f"Module Herfindahl-Hirschman Index is {round(hhi, 1)}/100."
            ]

            modules_analysis.append({
                "module_path": mod_name,
                "criticality": criticality,
                "top_contributor": top_author,
                "top_contributor_share": top_share,
                "module_hhi": round(hhi, 1),
                "knowledge_concentration_risk": concentration_risk,
                "contributors": shares,
                "evidence": evidence
            })

        # Overall repository concentration score (average HHI across modules)
        avg_hhi = (sum(all_hhi_scores) / max(len(all_hhi_scores), 1)) if all_hhi_scores else 20.0
        overall_concentration_hhi = round(min(100.0, avg_hhi), 1)

        # Socio-Technical Risk Score (fuses concentration with critical module bottlenecks)
        crit_ratio = len(critical_concentrated) / max(len(modules_analysis), 1)
        socio_technical_risk = round(min(100.0, (overall_concentration_hhi * 0.5) + (crit_ratio * 50.0)), 1)

        # Contributor summary (distribution only, not performance judgment)
        contributors_summary = []
        total_commits_all = sum(s["commits"] for s in author_stats.values()) or 1
        for email, s in author_stats.items():
            commit_ratio = round((s["commits"] / total_commits_all) * 100, 1)
            contributors_summary.append({
                "name": s["name"],
                "email": email,
                "commit_count": s["commits"],
                "commit_percentage": commit_ratio,
                "lines_added": s["added"],
                "lines_deleted": s["deleted"]
            })

        contributors_summary.sort(key=lambda x: x["commit_count"], reverse=True)

        formula_explanation = (
            "Ownership Concentration (HHI) measures pure distribution: sum(share_i^2). "
            "Socio-Technical Risk = (HHI * 0.5) + (critical_silos/total_modules * 50), "
            "weighting concentration by the operational criticality of affected modules."
        )

        return {
            "overall_concentration_score": overall_concentration_hhi,
            "socio_technical_risk_score": socio_technical_risk,
            "concentration_level": cls._level(overall_concentration_hhi),
            "socio_technical_level": cls._level(socio_technical_risk),
            "critical_concentrated_modules": critical_concentrated,
            "modules": modules_analysis,
            "contributors_summary": contributors_summary,
            "formula_explanation": formula_explanation
        }
