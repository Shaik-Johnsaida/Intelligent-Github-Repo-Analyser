import statistics
from collections import defaultdict
from datetime import datetime, timezone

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
                dt = datetime.fromisoformat(str(c["datetime"]).replace("Z", "+00:00"))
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
            try:
                dt = datetime.fromisoformat(str(last_commit["datetime"]).replace("Z", "+00:00"))
            except Exception:
                dt = datetime.now(timezone.utc)

            # Calibrated window indicators
            source_churn_in_bucket = sum(
                (c["insertions"] + c["deletions"]) for c in bucket
            )
            defect_commits_in_bucket = sum(1 for c in bucket if c.get("is_defect_fix"))
            refactors_in_bucket = sum(1 for c in bucket if c.get("is_refactor"))
            total_bucket_commits = max(len(bucket), 1)
            authors_in_bucket = set(
                c.get("author_hash") or c.get("author_email") or c.get("author_name", "")
                for c in bucket
            )

            # Normalized bounded signals (P0.2, P1.3):
            # 1. Churn Surge: Sublinear scale (0 - 25 pts)
            churn_factor = min(25.0, (source_churn_in_bucket / 3500.0) * 20.0)
            # 2. Defect Repair Pressure: (0 - 30 pts)
            defect_ratio = defect_commits_in_bucket / total_bucket_commits
            defect_factor = min(30.0, defect_ratio * 40.0)
            # 3. Contributor Concentration in window: (0 - 15 pts)
            author_factor = 15.0 if len(authors_in_bucket) == 1 and total_bucket_commits >= 2 else (8.0 if len(authors_in_bucket) == 2 else 0.0)
            # 4. Refactoring mitigation: (-12 pts max)
            refactor_relief = min(12.0, refactors_in_bucket * 2.5)

            # Baseline 15.0 pts (calibrated monthly velocity risk)
            score = round(min(100.0, max(10.0, 15.0 + churn_factor + defect_factor + author_factor - refactor_relief)), 1)
            scores_history.append(score)

            delta = round(score - prev_score, 1) if prev_score is not None else 0.0

            # Explicit shift explanation (P0.2)
            if prev_score is None:
                shift_explanation = f"Initial period baseline ({score}/100) established across {total_bucket_commits} commits ({source_churn_in_bucket} lines churned)."
            elif delta > 0:
                shift_explanation = (
                    f"Score increased by +{delta} pts (from {prev_score} to {score}) driven by a burst of {source_churn_in_bucket} churned lines, "
                    f"{defect_commits_in_bucket} defect remediation commits ({round(defect_ratio * 100, 1)}% of period revisions), and {len(authors_in_bucket)} active contributor(s)."
                )
            elif delta < 0:
                shift_explanation = (
                    f"Score decreased by {delta} pts (from {prev_score} to {score}) reflecting stabilization: "
                    f"reduced churn ({source_churn_in_bucket} lines), {refactors_in_bucket} refactoring actions, and minimal defect pressure."
                )
            else:
                shift_explanation = f"Score remained stable at {score}/100 across {total_bucket_commits} incremental commits."

            # Evidence-based root-cause correlation (P0.4: strict non-causal language)
            root_causes = []
            events = []

            if source_churn_in_bucket > 2500:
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
                "score_type": "PERIOD_VELOCITY",
                "recorded_at": dt,
                "shift_explanation": shift_explanation,
                "contributing_events": events if events else ["Routine incremental changes"],
                "root_cause_analysis": root_causes,
                "metrics": {
                    "churn_lines": source_churn_in_bucket,
                    "commits_count": total_bucket_commits,
                    "defect_commits": defect_commits_in_bucket,
                    "refactor_commits": refactors_in_bucket,
                    "active_authors": len(authors_in_bucket)
                }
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
