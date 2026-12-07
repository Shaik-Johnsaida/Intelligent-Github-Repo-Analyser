import statistics


def build_shift_explanation(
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


def build_period_causes(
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
