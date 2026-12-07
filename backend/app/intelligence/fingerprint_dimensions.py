import math
from app.intelligence.code_dimensions import (
    risk_level,
    score_structural_dimension,
    score_technical_debt_dimension,
)
from app.intelligence.process_dimensions import (
    score_defect_dimension,
    score_volatility_dimension,
)

__all__ = [
    "risk_level",
    "score_structural_dimension",
    "score_defect_dimension",
    "score_technical_debt_dimension",
    "score_test_dimension",
    "score_volatility_dimension",
    "score_dependency_dimension",
    "score_socio_technical_dimension",
]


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
