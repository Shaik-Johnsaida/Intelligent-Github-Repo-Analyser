import math
from app.intelligence.code_dimensions import risk_level
from app.static_analysis.language_detector import LanguageDetector


def score_defect_dimension(git_data: dict, test_data: dict, source_loc_safe: int) -> dict:
    has_history = git_data.get("has_sufficient_history", False)
    file_churn = git_data.get("file_churn", {})
    total_commits = max(git_data.get("total_commits", 0), 1)

    defect_fixes_total = sum(
        c.get("defect_fixes", 0) for p, c in file_churn.items() if LanguageDetector.is_source_code(p)
    )
    defect_source_files = [
        p for p, c in file_churn.items()
        if c.get("defect_fixes", 0) > 0 and LanguageDetector.is_source_code(p)
    ]

    defect_commit_ratio = defect_fixes_total / total_commits
    defects_per_kloc = defect_fixes_total / (source_loc_safe / 1000.0)
    protection_ratio = test_data.get("protection_ratio", 0.0)

    if has_history:
        commit_ratio_pts = min(30.0, (defect_commit_ratio / 0.50) * 30.0)
        density_pts = min(35.0, (1.0 - math.exp(-defects_per_kloc / 8.0)) * 35.0)
        test_exposure = 1.0 + (0.25 * (1.0 - (protection_ratio / 100.0)))
        defect_score = min(100.0, round((commit_ratio_pts + density_pts) * test_exposure, 1))
        evidence = [
            f"{defect_fixes_total} commits explicitly addressed bugs or issues ({round(defect_commit_ratio * 100, 1)}% of commit history).",
            f"Historical defect patch density is {round(defects_per_kloc, 2)} fixes per 1,000 source LOC.",
            f"{len(defect_source_files)} source files required historical defect remediation.",
            f"Test protection modifier: {round(test_exposure, 2)}x based on {protection_ratio}% automated test coverage."
        ]
    else:
        defect_score = 15.0
        evidence = ["Insufficient historical commit depth (< 5 commits) to reliably quantify defect risk."]

    classification = git_data.get("defect_classification_summary", {})
    return {
        "name": "Defect Risk",
        "score": defect_score,
        "level": risk_level(defect_score),
        "evidence": evidence,
        "contributing_factors": (
            ["Recurring defect remediation hotspots"]
            if defect_source_files
            else ["Low historical defect incidence"]
        ),
        "responsible_components": defect_source_files[:5],
        "metrics": {
            "formula": "round((min(30, (ratio/0.50)*30) + (1-exp(-density/8))*35) * (1 + 0.25*(1-protection/100)), 1)",
            "defect_commit_ratio": round(defect_commit_ratio, 3),
            "defects_per_kloc": round(defects_per_kloc, 2),
            "classification_method": classification.get("method", "Word-boundary regex with issue tracker ticket linkage"),
            "verified_issue_fixes": classification.get("verified_issue_fixes_count", 0),
            "calibration_note": "A high percentage of bug-fixing commits reflects project maturity and active maintenance practices alongside defect risk."
        }
    }


def score_volatility_dimension(git_data: dict, total_source_files: int, source_loc_safe: int) -> dict:
    has_history = git_data.get("has_sufficient_history", False)
    file_churn = git_data.get("file_churn", {})
    source_churn = {p: c for p, c in file_churn.items() if LanguageDetector.is_source_code(p)}
    hotspots = [p for p, c in source_churn.items() if c.get("commits", 0) > 5]
    total_churn_lines = sum(c.get("added", 0) + c.get("deleted", 0) for c in source_churn.values())
    churn_rate = total_churn_lines / source_loc_safe
    hotspot_ratio = len(hotspots) / total_source_files

    if has_history:
        vol_score = min(100.0, round(min(churn_rate * 8.0, 40.0) + (hotspot_ratio * 60.0), 1))
        evidence = [
            f"{len(hotspots)} source files ({round(hotspot_ratio * 100, 1)}%) identified as high-frequency revision hotspots.",
            f"Historical source churn rate is {round(churn_rate, 2)} modified lines per current LOC."
        ]
    else:
        vol_score = 10.0
        evidence = ["Insufficient commit history to observe longitudinal churn volatility."]

    return {
        "name": "Change Volatility",
        "score": vol_score,
        "level": risk_level(vol_score),
        "evidence": evidence,
        "contributing_factors": (
            ["Core modules undergo frequent revisions"]
            if hotspots
            else ["Stable commit revision cadence"]
        ),
        "responsible_components": hotspots[:5],
        "metrics": {
            "formula": "min(100, min(churn_rate * 8, 40) + (hotspot_files/total_source * 60))",
            "churn_rate": round(churn_rate, 2),
            "hotspot_ratio": round(hotspot_ratio, 3)
        }
    }
