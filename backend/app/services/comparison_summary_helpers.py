from app.schemas.comparison import DimensionDeltaItem, FileDeltaItem, FixPriorityChanges
from app.services.comparison_contract_diff import compare_contracts
from app.services.snapshot_store import VERDICT_THRESHOLD

__all__ = ["compare_contracts", "build_template_summary"]


def build_template_summary(
    verdict: str,
    before: float,
    after: float,
    overall_delta: float,
    dimensions: list[DimensionDeltaItem],
    top_risen: list[FileDeltaItem],
    top_fell: list[FileDeltaItem],
    fix_changes: FixPriorityChanges,
) -> str:
    abs_delta = abs(overall_delta)
    if verdict == "Risk decreased":
        lead = f"Risk decreased by {abs_delta:.1f} points ({before:.1f} to {after:.1f})."
        best_dim = min(dimensions, key=lambda d: d.delta)
        detail = ""
        if best_dim.delta < 0:
            detail = f" Biggest improvement: {best_dim.name} ({best_dim.delta:+.1f})"
            if best_dim.key == "test":
                newly_tested = sum(1 for f in top_fell if not f.has_test_before and f.has_test_after)
                if newly_tested > 0:
                    detail += f" because tests were added for {newly_tested} file(s)"
            elif fix_changes.resolved:
                detail += f" with {len(fix_changes.resolved)} fix-priority item(s) resolved"
            detail += "."
        return lead + detail

    if verdict == "Risk increased":
        lead = f"Risk increased by {abs_delta:.1f} points ({before:.1f} to {after:.1f})."
        worst_dim = max(dimensions, key=lambda d: d.delta)
        detail = ""
        if worst_dim.delta > 0:
            detail = f" Biggest driver: {worst_dim.name} ({worst_dim.delta:+.1f})"
            if top_risen:
                detail += f" led by {top_risen[0].path}"
            detail += "."
        return lead + detail

    return (
        f"No meaningful change ({overall_delta:+.1f} points, {before:.1f} to {after:.1f}; "
        f"verdict threshold is +/-{VERDICT_THRESHOLD:.1f} points)."
    )
