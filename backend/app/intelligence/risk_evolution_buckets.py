from collections import defaultdict
from datetime import datetime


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
