from app.intelligence.risk_evolution_helpers import (
    build_timeline_point,
    classify_trajectory,
    group_commits_by_month,
    sample_periods,
)


class RiskEvolutionEngine:
    """
    Computes longitudinal risk progression across chronological calendar windows.
    Eliminates duplicate periods, calculates mathematically consistent trajectory trends,
    and describes root-causes using correlated evidence attribution.
    """

    @staticmethod
    def compute_evolution(commits: list[dict], file_churn: dict, dep_data: dict, test_data: dict) -> dict:
        if not commits:
            return {
                "timeline": [],
                "overall_trend": "STABLE",
                "significant_shifts": [],
                "trajectory_summary": "Insufficient commit history to establish longitudinal trajectory.",
            }

        monthly_buckets = group_commits_by_month(commits)
        selected_periods = sample_periods(sorted(monthly_buckets.keys()))

        timeline_points = []
        scores_history = []
        prev_score = None

        for period in selected_periods:
            point = build_timeline_point(period, monthly_buckets[period], prev_score)
            timeline_points.append(point)
            scores_history.append(point["risk_score"])
            prev_score = point["risk_score"]

        trend, summary = classify_trajectory(scores_history)
        significant_shifts = [p for p in timeline_points if abs(p["risk_delta"]) >= 8.0]

        return {
            "timeline": timeline_points,
            "overall_trend": trend,
            "trajectory_summary": summary,
            "significant_shifts": significant_shifts,
        }
