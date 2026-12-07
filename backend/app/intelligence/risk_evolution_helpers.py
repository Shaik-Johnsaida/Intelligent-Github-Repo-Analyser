import statistics
from collections import defaultdict
from datetime import datetime, timezone


def group_commits_by_month(commits: list[dict]) -> dict[str, list[dict]]:
    """Groups commits chronologically by YYYY-MM calendar period."""
    monthly_buckets: dict[str, list[dict]] = defaultdict(list)
    for c in reversed(commits):
        try:
            dt = datetime.fromisoformat(str(c["datetime"]).replace("Z", "+00:00"))
            period_key = dt.strftime("%Y-%m")
        except Exception:
            period_key = "Initial"
        monthly_buckets[period_key].append(c)
    return monthly_buckets


def sample_periods(sorted_periods: list[str], max_points: int = 12) -> list[str]:
    """Samples up to max_points periods evenly while always retaining the latest period."""
    if len(sorted_periods) <= max_points:
        return sorted_periods
    step = len(sorted_periods) / float(max_points)
    sampled = [sorted_periods[int(i * step)] for i in range(max_points)]
    if sorted_periods[-1] not in sampled:
        sampled[-1] = sorted_periods[-1]
    return sampled


def _build_shift_explanation(
    score: float,
    prev_score: float | None,
    delta: float,
    commits_count: int,
    churn_lines: int,
    defect_commits: int,
    defect_ratio: float,
    refactors_count: int,
    authors_count: int,
) -> str:
    if prev_score is None:
        return (
            f"Initial period baseline ({score}/100) established across {commits_count} commits "
            f"({churn_lines} lines churned)."
        )
    if delta > 0:
        return (
            f"Score increased by +{delta} pts (from {prev_score} to {score}) driven by a burst of {churn_lines} churned lines, "
            f"{defect_commits} defect remediation commits ({round(defect_ratio * 100, 1)}% of period revisions), "
            f"and {authors_count} active contributor(s)."
        )
    if delta < 0:
        return (
            f"Score decreased by {delta} pts (from {prev_score} to {score}) reflecting stabilization: "
            f"reduced churn ({churn_lines} lines), {refactors_count} refactoring actions, and minimal defect pressure."
        )
    return f"Period velocity risk remained unchanged at {score}/100 across {commits_count} routine commits."


def _build_period_causes(
    churn_lines: int,
    defect_commits: int,
    defect_ratio: float,
    refactors_count: int,
    authors_count: int,
    commits_count: int,
) -> tuple[list[str], list[dict]]:
    events: list[str] = []
    root_causes: list[dict] = []

    if churn_lines > 500:
        events.append(f"{churn_lines} lines modified")
        root_causes.append({
            "event_type": "Modification Burst",
            "description": f"Elevated revision volume with {churn_lines} source lines altered in period.",
            "association": "primary driver",
            "evidence": {"churn_lines": churn_lines},
        })
    if defect_commits > 0:
        events.append(f"{defect_commits} defect fixes")
        root_causes.append({
            "event_type": "Defect Remediation Spike",
            "description": f"{defect_commits} commits explicitly targeted bug fixes ({round(defect_ratio * 100, 1)}% of revisions).",
            "association": "primary driver",
            "evidence": {"defect_commits": defect_commits},
        })
    if authors_count == 1 and commits_count >= 2:
        events.append("Single-author bottleneck")
        root_causes.append({
            "event_type": "Concentration Risk",
            "description": "All revisions in this window were authored by a single contributor.",
            "association": "potential contributor",
            "evidence": {"active_authors": authors_count},
        })
    if refactors_count > 0:
        events.append(f"{refactors_count} refactoring actions")
        root_causes.append({
            "event_type": "Refactoring Activity",
            "description": "Refactoring actions detected that helped mitigate structural complexity.",
            "association": "potential contributor",
            "evidence": {"refactor_commits": refactors_count},
        })

    return events, root_causes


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

    shift_explanation = _build_shift_explanation(
        score, prev_score, delta, commits_count, churn_lines, defect_commits, defect_ratio, refactors_count, authors_count
    )
    events, root_causes = _build_period_causes(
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
        "contributing_events": events if events else ["Routine incremental changes"],
        "root_cause_analysis": root_causes,
        "metrics": {
            "churn_lines": churn_lines,
            "commits_count": commits_count,
            "defect_commits": defect_commits,
            "refactor_commits": refactors_count,
            "active_authors": authors_count,
        },
    }


def classify_trajectory(scores_history: list[float]) -> tuple[str, str]:
    if len(scores_history) < 2:
        return "STABLE", "Stable baseline across available history."
    net_delta = scores_history[-1] - scores_history[0]
    std_dev = statistics.stdev(scores_history) if len(scores_history) >= 3 else abs(net_delta)

    if net_delta >= 10.0:
        return (
            "INCREASING",
            f"Risk trajectory is increasing (+{round(net_delta, 1)} pts over observed periods), indicating deteriorating stability.",
        )
    if net_delta <= -10.0:
        return (
            "DECREASING",
            f"Risk trajectory is decreasing ({round(net_delta, 1)} pts over observed periods), indicating improving repository stability.",
        )
    if std_dev > 12.0:
        return (
            "VOLATILE",
            f"Risk trajectory is volatile (standard deviation {round(std_dev, 1)}), reflecting alternating churn and stabilization cycles.",
        )
    return "STABLE", f"Risk trajectory is stable (net shift {round(net_delta, 1)} pts across observed periods)."
