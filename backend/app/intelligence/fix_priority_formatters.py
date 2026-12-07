from pathlib import Path


def build_rationale_and_recommendations(
    path: str,
    mod_name: str,
    loc: int,
    complexity: int,
    commits: int,
    defects: int,
    dependents: int,
    is_unprotected: bool,
    is_concentrated: bool,
    composite_score: float,
    post_remediation_score: float,
    risk_reduction_pts: float,
    risk_reduction_pct: float,
) -> tuple[str, str]:
    reasons: list[str] = []
    if defects > 0:
        reasons.append(f"{defects} historical bug fixes")
    if complexity > 15:
        reasons.append(f"cyclomatic complexity {complexity}")
    if dependents > 0:
        reasons.append(f"{dependents} downstream dependents")
    if is_unprotected:
        reasons.append("unprotected by tests")
    if is_concentrated:
        reasons.append("single-contributor ownership silo")

    rationale = (
        f"Ranked based on {', '.join(reasons) if reasons else 'baseline maintenance score'}. "
        f"Remediation reduces risk from {composite_score} to {post_remediation_score} "
        f"(+{risk_reduction_pts} pts / {risk_reduction_pct}% reduction)."
    )

    recs: list[str] = []
    if is_unprotected:
        recs.append(
            f"Author automated regression tests for '{Path(path).name}' (currently 0% test coverage; "
            f"{dependents} downstream modules depend on its exports)."
        )
    if complexity > 15:
        recs.append(
            f"Decompose complex control flow (cyclomatic complexity: {complexity}, {loc} LOC) "
            "into smaller single-responsibility helper functions."
        )
    if defects > 0:
        recs.append(
            f"Audit {defects} historical bug-fix patches in this file to verify boundary validations and prevent regression."
        )
    if is_concentrated:
        recs.append(
            f"Conduct knowledge transfer and peer review for module '{mod_name}' to dismantle single-contributor ownership silo."
        )
    if commits > 5:
        recs.append(
            f"Stabilize change cadence ({commits} historical revisions); require regression checks before future modifications."
        )
    if not recs:
        recs.append(
            f"Maintain routine test coverage and monitor interface changes across {dependents} downstream dependents."
        )

    return rationale, " ".join(recs)
