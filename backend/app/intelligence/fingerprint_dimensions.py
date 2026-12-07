import math
from app.static_analysis.language_detector import LanguageDetector


def risk_level(score: float) -> str:
    """Maps a 0-100 numerical score to a categorical risk level."""
    if score >= 75.0:
        return "CRITICAL"
    if score >= 50.0:
        return "HIGH"
    if score >= 25.0:
        return "MEDIUM"
    return "LOW"


def score_structural_dimension(source_files: list[dict], source_ast: dict, source_loc_safe: int) -> dict:
    total_source_files = max(len(source_files), 1)
    high_complex_files = [
        p for p, d in source_ast.items()
        if d.get("cyclomatic_complexity", 0) > 15
    ]
    total_cyclomatic = sum(d.get("cyclomatic_complexity", 1) for d in source_ast.values())
    avg_complexity = total_cyclomatic / max(len(source_ast), 1)
    complexity_density = (total_cyclomatic / source_loc_safe) * 100
    high_complex_ratio = len(high_complex_files) / total_source_files

    density_pts = min(35.0, (complexity_density / 25.0) * 35.0)
    ratio_pts = min(45.0, (high_complex_ratio / 0.35) * 45.0)
    score = min(100.0, round(density_pts + ratio_pts, 1))

    return {
        "name": "Structural Risk",
        "score": score,
        "level": risk_level(score),
        "evidence": [
            f"Complexity density is {round(complexity_density, 2)} per 100 source LOC.",
            f"{len(high_complex_files)} of {total_source_files} source files ({round(high_complex_ratio * 100, 1)}%) exceed cyclomatic threshold of 15.",
            f"Average source cyclomatic complexity is {round(avg_complexity, 1)}."
        ],
        "contributing_factors": (
            ["High branching density in core modules"]
            if high_complex_files
            else ["Well-partitioned modular control flow"]
        ),
        "responsible_components": high_complex_files[:5],
        "metrics": {
            "formula": "round(min(35, (density/25)*35) + min(45, (ratio/0.35)*45), 1)",
            "complexity_density": round(complexity_density, 2),
            "high_complexity_ratio": round(high_complex_ratio, 3),
            "avg_complexity": round(avg_complexity, 1),
            "calibration_note": "Structural scores reflect maintainability friction and cognitive complexity; high LOC alone does not imply defect risk."
        }
    }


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


def score_technical_debt_dimension(source_files: list[dict], source_ast: dict) -> dict:
    total_source_files = max(len(source_files), 1)
    source_debt_scores = [d.get("technical_debt_score", 0) for d in source_ast.values()]
    avg_debt = sum(source_debt_scores) / max(len(source_debt_scores), 1)
    high_debt_files = [p for p, d in source_ast.items() if d.get("technical_debt_score", 0) > 40]
    high_debt_ratio = len(high_debt_files) / total_source_files
    debt_score = min(100.0, round((avg_debt * 0.6) + (high_debt_ratio * 40.0), 1))

    return {
        "name": "Technical Debt Risk",
        "score": debt_score,
        "level": risk_level(debt_score),
        "evidence": [
            f"Mean technical debt index across source files is {round(avg_debt, 1)}/100.",
            f"{len(high_debt_files)} source files ({round(high_debt_ratio * 100, 1)}%) exhibit high complexity-density debt."
        ],
        "contributing_factors": (
            ["Structural token density and maintenance overhead"]
            if high_debt_files
            else ["Low technical debt indicators"]
        ),
        "responsible_components": high_debt_files[:5],
        "metrics": {
            "formula": "round((avg_debt_index * 0.6) + (high_debt_files/total_source * 40), 1)",
            "avg_debt_index": round(avg_debt, 1),
            "high_debt_ratio": round(high_debt_ratio, 3)
        }
    }


def score_test_dimension(test_data: dict, total_source_files: int) -> dict:
    protection_ratio = test_data.get("protection_ratio", 0.0)
    has_tests = test_data.get("has_tests", False)

    if not has_tests:
        test_score = 85.0
        evidence = ["No automated tests detected in repository."]
    else:
        test_score = max(5.0, round(100.0 - (protection_ratio * 0.95), 1))
        evidence = [
            f"Source test protection ratio is {protection_ratio}% across {test_data.get('total_source_files', total_source_files)} source components.",
            f"{test_data.get('total_test_files', 0)} test files mapped to source modules."
        ]

    return {
        "name": "Test Risk",
        "score": test_score,
        "level": risk_level(test_score),
        "evidence": evidence,
        "contributing_factors": (
            ["Gaps in automated test protection"]
            if test_score > 40
            else ["Comprehensive test harness detected"]
        ),
        "responsible_components": test_data.get("unprotected_sources_sample", [])[:5],
        "metrics": {
            "formula": "if has_tests then 100 - (protection_ratio * 0.95) else 85",
            "protection_ratio": protection_ratio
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


def score_dependency_dimension(dep_data: dict) -> dict:
    total_deps = dep_data.get("total_dependencies", 0)
    dep_score = round(min(100.0, 100.0 * (1.0 - math.exp(-total_deps / 160.0))), 1)
    return {
        "name": "Dependency Risk",
        "score": dep_score,
        "level": risk_level(dep_score),
        "evidence": [
            f"{total_deps} declared external dependencies across {len(dep_data.get('manifests_found', []))} manifests.",
            f"Sublinear external attack surface score calibrated at {dep_score}/100."
        ],
        "contributing_factors": (
            ["Expansive external dependency surface"]
            if dep_score > 50
            else ["Moderate/minimal third-party dependencies"]
        ),
        "responsible_components": list(dep_data.get("dependencies", {}).keys())[:5],
        "metrics": {
            "formula": "round(100 * (1 - exp(-total_dependencies / 160)), 1)",
            "total_dependencies": total_deps,
            "calibration_note": "Dependency counts represent third-party integration surface and supply-chain maintenance exposure; dependencies are not presumed inherently defective."
        }
    }


def score_socio_technical_dimension(ownership_data: dict) -> dict:
    concentration_hhi = ownership_data.get("overall_concentration_score", 20.0)
    critical_concentrated = ownership_data.get("critical_concentrated_modules", [])
    total_modules = max(len(ownership_data.get("modules", [])), 1)
    crit_silo_ratio = len(critical_concentrated) / total_modules
    socio_score = min(100.0, round((concentration_hhi * 0.5) + (crit_silo_ratio * 50.0), 1))

    return {
        "name": "Socio-Technical Risk",
        "score": socio_score,
        "level": risk_level(socio_score),
        "evidence": [
            f"Ownership Concentration (HHI) is {round(concentration_hhi, 1)}/100.",
            f"{len(critical_concentrated)} of {total_modules} modules ({round(crit_silo_ratio * 100, 1)}%) are critical and single-contributor dominated."
        ],
        "contributing_factors": (
            ["High-criticality modules bottlenecked on single authors"]
            if critical_concentrated
            else ["Healthy knowledge redundancy across modules"]
        ),
        "responsible_components": critical_concentrated[:5],
        "metrics": {
            "formula": "round((concentration_hhi * 0.5) + (critical_silos/total_modules * 50), 1)",
            "concentration_hhi": concentration_hhi,
            "critical_silo_ratio": round(crit_silo_ratio, 3)
        }
    }
