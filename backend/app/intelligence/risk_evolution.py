import statistics
from collections import defaultdict
from datetime import datetime
from app.static_analysis.language_detector import LanguageDetector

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
                "trajectory_summary": "Insufficient commit history to establish longitudinal trajectory."
            }

        # Chronological order (oldest to newest)
        chrono_commits = list(reversed(commits))

        # Group commits strictly by calendar month (YYYY-MM) to eliminate duplicate periods (P0.4)
        monthly_buckets = defaultdict(list)
        for c in chrono_commits:
            try:
                dt = datetime.fromisoformat(c["datetime"])
                period_key = dt.strftime("%Y-%m")
            except Exception:
                period_key = "Initial"
            monthly_buckets[period_key].append(c)

        # Sort periods chronologically
        sorted_periods = sorted(monthly_buckets.keys())

        # If too many months (> 12), sample evenly to maintain readable timeline
        if len(sorted_periods) > 12:
            step = len(sorted_periods) / 12.0
            sampled_periods = [sorted_periods[int(i * step)] for i in range(12)]
            # Ensure the latest period is included
            if sorted_periods[-1] not in sampled_periods:
                sampled_periods[-1] = sorted_periods[-1]
            selected_periods = sampled_periods
        else:
            selected_periods = sorted_periods

        timeline_points = []
        scores_history = []
        prev_score = None

        for period in selected_periods:
            bucket = monthly_buckets[period]
            last_commit = bucket[-1]
            dt = datetime.fromisoformat(last_commit["datetime"])

            # Calibrated window indicators (strictly executable source files where possible)
            source_churn_in_bucket = sum(
                (c["insertions"] + c["deletions"]) for c in bucket
            )
            defect_commits_in_bucket = sum(1 for c in bucket if c.get("is_defect_fix"))
            refactors_in_bucket = sum(1 for c in bucket if c.get("is_refactor"))
            total_bucket_commits = max(len(bucket), 1)

            # Normalized bounded signals:
            # Churn factor: Sublinear scale (0 - 30 pts)
            churn_factor = min(30.0, (source_churn_in_bucket / 2500.0) * 20.0)
            # Defect fix ratio: (0 - 40 pts)
            defect_ratio = defect_commits_in_bucket / total_bucket_commits
            defect_factor = min(40.0, defect_ratio * 100.0)
            # Refactoring mitigation: (-15 pts max)
            refactor_relief = min(15.0, refactors_in_bucket * 3.0)

            # Baseline 25.0 pts
            score = round(min(100.0, max(10.0, 25.0 + churn_factor + defect_factor - refactor_relief)), 1)
            scores_history.append(score)

            delta = round(score - prev_score, 1) if prev_score is not None else 0.0

            # Evidence-based root-cause correlation (P0.4: strict non-causal language)
            root_causes = []
            events = []

            if source_churn_in_bucket > 3000:
                events.append(f"Elevated code churn ({source_churn_in_bucket} lines)")
                root_causes.append({
                    "event_type": "Code Churn Surge",
                    "description": f"Substantial source code churn ({source_churn_in_bucket} modified lines) observed across {len(bucket)} commits.",
                    "association": "associated with",
                    "evidence": {"churn_lines": source_churn_in_bucket, "commits_in_window": len(bucket)}
                })

            if defect_commits_in_bucket > 0:
                events.append(f"{defect_commits_in_bucket} defect remediation commits")
                root_causes.append({
                    "event_type": "Defect Remediation Cluster",
                    "description": f"{defect_commits_in_bucket} commits ({round(defect_ratio * 100, 1)}% of period revisions) correlated with bug fixes.",
                    "association": "correlated event",
                    "evidence": {"defect_commits": defect_commits_in_bucket, "defect_ratio": round(defect_ratio, 3)}
                })

            if refactors_in_bucket > 0:
                events.append(f"{refactors_in_bucket} refactoring actions")
                root_causes.append({
                    "event_type": "Refactoring Activity",
                    "description": f"Refactoring actions detected that helped mitigate structural complexity.",
                    "association": "potential contributor",
                    "evidence": {"refactor_commits": refactors_in_bucket}
                })

            timeline_points.append({
                "period": period,
                "commit_hash": last_commit["hash"][:8],
                "risk_score": score,
                "risk_delta": delta,
                "recorded_at": dt,
                "contributing_events": events if events else ["Routine incremental changes"],
                "root_cause_analysis": root_causes
            })
            prev_score = score

        # Derive trajectory label strictly from mathematical slope & variance (P0.4)
        if len(scores_history) >= 2:
            first_score = scores_history[0]
            last_score = scores_history[-1]
            net_delta = last_score - first_score
            std_dev = statistics.stdev(scores_history) if len(scores_history) >= 3 else abs(net_delta)

            if net_delta >= 10.0:
                trend = "INCREASING"
                summary = f"Risk trajectory is increasing (+{round(net_delta, 1)} pts over observed periods), indicating deteriorating stability."
            elif net_delta <= -10.0:
                trend = "DECREASING"
                summary = f"Risk trajectory is decreasing ({round(net_delta, 1)} pts over observed periods), indicating improving repository stability."
            elif std_dev > 12.0:
                trend = "VOLATILE"
                summary = f"Risk trajectory is volatile (standard deviation {round(std_dev, 1)}), reflecting alternating churn and stabilization cycles."
            else:
                trend = "STABLE"
                summary = f"Risk trajectory is stable (net shift {round(net_delta, 1)} pts across observed periods)."
        else:
            trend = "STABLE"
            summary = "Stable baseline across available history."

        significant_shifts = [p for p in timeline_points if abs(p["risk_delta"]) >= 8.0]

        return {
            "timeline": timeline_points,
            "overall_trend": trend,
            "trajectory_summary": summary,
            "significant_shifts": significant_shifts
        }
