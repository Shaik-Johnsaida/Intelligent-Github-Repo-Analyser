from collections import defaultdict
from datetime import datetime

class RiskEvolutionEngine:
    """Calculates risk evolution across commit milestones and correlates shifts with root-cause events."""

    @staticmethod
    def compute_evolution(commits: list[dict], file_churn: dict, dep_data: dict, test_data: dict) -> dict:
        if not commits:
            return {
                "timeline": [],
                "overall_trend": "STABLE",
                "significant_shifts": []
            }

        # Chronological order (oldest to newest)
        chrono_commits = list(reversed(commits))
        total = len(chrono_commits)

        # Create 5 to 10 milestone intervals
        bucket_size = max(1, total // 6)
        milestones = []
        for i in range(0, total, bucket_size):
            chunk = chrono_commits[i : i + bucket_size]
            if chunk:
                milestones.append(chunk)

        timeline_points = []
        prev_score = 30.0

        for idx, bucket in enumerate(milestones):
            last_commit = bucket[-1]
            dt = datetime.fromisoformat(last_commit["datetime"])
            period_label = dt.strftime("%Y-%m")

            # Calculate accumulated risk indicators at this milestone
            churn_in_bucket = sum(c["insertions"] + c["deletions"] for c in bucket)
            defect_in_bucket = sum(1 for c in bucket if c["is_defect_fix"])
            refactors_in_bucket = sum(1 for c in bucket if c["is_refactor"])

            # Compute dynamic score
            churn_factor = min(35.0, (churn_in_bucket / 500.0) * 10.0)
            defect_factor = min(35.0, defect_in_bucket * 12.0)
            baseline = 25.0
            score = round(min(100.0, max(10.0, baseline + churn_factor + defect_factor - (refactors_in_bucket * 5.0))), 1)

            delta = round(score - prev_score, 1) if idx > 0 else 0.0

            # Correlated root causes
            root_causes = []
            events = []
            if churn_in_bucket > 1000:
                events.append(f"Large code churn ({churn_in_bucket} lines)")
                root_causes.append({
                    "event_type": "Code Churn Surge",
                    "description": f"Extensive file changes ({churn_in_bucket} insertions/deletions) observed across {len(bucket)} commits.",
                    "association": "associated with",
                    "evidence": {"churn_lines": churn_in_bucket, "commits": len(bucket)}
                })
            if defect_in_bucket > 0:
                events.append(f"{defect_in_bucket} defect/bug fixes")
                root_causes.append({
                    "event_type": "Defect Remediation Cluster",
                    "description": f"{defect_in_bucket} commits explicitly resolved defects or bugs during this period.",
                    "association": "correlated event",
                    "evidence": {"defect_commits": defect_in_bucket}
                })
            if refactors_in_bucket > 0:
                events.append(f"{refactors_in_bucket} refactoring events")
                root_causes.append({
                    "event_type": "Refactoring Activity",
                    "description": f"Refactoring actions detected that helped mitigate structural complexity.",
                    "association": "potential contributor",
                    "evidence": {"refactor_commits": refactors_in_bucket}
                })

            timeline_points.append({
                "period": period_label,
                "commit_hash": last_commit["hash"][:8],
                "risk_score": score,
                "risk_delta": delta,
                "recorded_at": dt,
                "contributing_events": events if events else ["Routine incremental changes"],
                "root_cause_analysis": root_causes
            })
            prev_score = score

        # Determine overall trend
        if len(timeline_points) >= 2:
            first_s = timeline_points[0]["risk_score"]
            last_s = timeline_points[-1]["risk_score"]
            if last_s - first_s > 15:
                trend = "INCREASING"
            elif first_s - last_s > 15:
                trend = "DECREASING"
            else:
                trend = "STABLE"
        else:
            trend = "STABLE"

        significant_shifts = [p for p in timeline_points if abs(p["risk_delta"]) >= 10.0]

        return {
            "timeline": timeline_points,
            "overall_trend": trend,
            "significant_shifts": significant_shifts
        }
