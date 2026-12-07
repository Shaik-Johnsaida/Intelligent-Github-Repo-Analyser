def classify_change_scope(affected_count: int) -> str:
    if affected_count == 0:
        return "ISOLATED"
    if affected_count <= 2:
        return "LOCAL"
    if affected_count <= 5:
        return "MODERATE"
    return "EXTENSIVE"


def impact_risk_level(total_risk: float) -> str:
    if total_risk >= 75.0:
        return "CRITICAL"
    if total_risk >= 50.0:
        return "HIGH"
    if total_risk >= 25.0:
        return "MEDIUM"
    return "LOW"


def build_impact_factors(
    s_churn: float,
    commit_count: int,
    defect_fixes: int,
    complexity: int,
    is_protected: bool,
    affected_count: int,
) -> list[str]:
    factors: list[str] = []
    if s_churn > 12:
        factors.append(f"High modification frequency ({commit_count} commits modifying this component)")
    if defect_fixes > 0:
        factors.append(f"Associated with {defect_fixes} historical defect/bug fix commits")
    if complexity > 15:
        factors.append(f"Elevated cyclomatic complexity ({complexity})")
    if not is_protected:
        factors.append("Low direct unit test protection identified")
    if affected_count > 0:
        factors.append(f"Coupled with {affected_count} downstream components")
    return factors if factors else ["Standard low-complexity change scope"]
