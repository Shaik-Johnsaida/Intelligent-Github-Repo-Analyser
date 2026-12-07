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
