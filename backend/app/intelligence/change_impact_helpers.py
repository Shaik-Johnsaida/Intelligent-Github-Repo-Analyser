from pathlib import Path
from app.intelligence.change_impact_formatters import (
    build_impact_factors,
    classify_change_scope,
    impact_risk_level,
)
from app.static_analysis.language_detector import LanguageDetector

__all__ = [
    "find_co_change_couplings",
    "find_structural_dependents",
    "classify_change_scope",
    "impact_risk_level",
    "build_impact_factors",
]


def find_co_change_couplings(clean_target: str, co_changes: dict) -> list[tuple[str, int]]:
    couplings: list[tuple[str, int]] = []
    for f1, targets in co_changes.items():
        if f1 == clean_target:
            for f2, cnt in targets.items():
                if LanguageDetector.is_source_code(f2):
                    couplings.append((f2, cnt))
        elif clean_target in targets and LanguageDetector.is_source_code(f1):
            couplings.append((f1, targets[clean_target]))
    couplings.sort(key=lambda x: x[1], reverse=True)
    return couplings


def find_structural_dependents(clean_target: str, ast_data: dict) -> list[str]:
    target_stem = Path(clean_target).stem
    return [
        other_file
        for other_file, o_ast in ast_data.items()
        if other_file != clean_target
        and LanguageDetector.is_source_code(other_file)
        and any(target_stem in imp for imp in o_ast.get("imports", []))
    ]
