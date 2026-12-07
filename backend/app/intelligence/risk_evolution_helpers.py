from datetime import datetime, timezone

from app.intelligence.risk_evolution_buckets import group_commits_by_month, sample_periods
from app.intelligence.risk_evolution_narratives import (
    build_period_causes,
    build_shift_explanation,
    classify_trajectory,
)

__all__ = [
    "group_commits_by_month",
    "sample_periods",
    "build_timeline_point",
    "classify_trajectory",
]


def build_timeline_point(period: str, bucket: list[dict], prev_score: float | None) -> dict:
    last_commit = bucket[-1]
    try:
        dt = datetime.fromisoformat(str(last_commit["datetime"]).replace("Z", "+00:00"))
    except Exception:
        dt = datetime.now(timezone.utc)

    churn_lines = sum((c["insertions"] + c["deletions"]) for c in bucket)
    defect_commits = sum(1 for c in bucket if c.get("is_defect_fix"))
    refactors_count = sum(1 for c in bucket if c.get("is_refactor"))
    commits_count = max(len(bucket), 1)
    authors = {
        c.get("author_hash") or c.get("author_email") or c.get("author_name", "")
        for c in bucket
    }
    authors_count = len(authors)

    churn_factor = min(25.0, (churn_lines / 3500.0) * 20.0)
    defect_ratio = defect_commits / commits_count
    defect_factor = min(30.0, defect_ratio * 40.0)
    author_factor = 15.0 if authors_count == 1 and commits_count >= 2 else (8.0 if authors_count == 2 else 0.0)
    refactor_relief = min(12.0, refactors_count * 2.5)

    score = round(min(100.0, max(10.0, 15.0 + churn_factor + defect_factor + author_factor - refactor_relief)), 1)
    delta = round(score - prev_score, 1) if prev_score is not None else 0.0

    shift_explanation = build_shift_explanation(
        score, prev_score, delta, commits_count, churn_lines, defect_commits, defect_ratio, refactors_count, authors_count
    )
    events, root_causes = build_period_causes(
        churn_lines, defect_commits, defect_ratio, refactors_count, authors_count, commits_count
    )

    return {
        "period": period,
        "commit_hash": last_commit["hash"][:8],
        "risk_score": score,
        "risk_delta": delta,
        "score_type": "PERIOD_VELOCITY",
        "recorded_at": dt,
        "shift_explanation": shift_explanation,
        "contributing_events": events or ["Routine incremental changes"],
        "root_cause_analysis": root_causes,
        "metrics": {
            "churn_lines": churn_lines,
            "commits_count": commits_count,
            "defect_commits": defect_commits,
            "refactor_commits": refactors_count,
            "active_authors": authors_count,
        },
    }
