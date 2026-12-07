from app.intelligence.risk_evolution import RiskEvolutionEngine


def test_risk_evolution_empty_commits():
    res = RiskEvolutionEngine.compute_evolution([], {}, {}, {})
    assert res["timeline"] == []
    assert res["overall_trend"] == "STABLE"
    assert res["significant_shifts"] == []


def test_risk_evolution_monthly_buckets_sampling_and_increasing_trend():
    commits = []
    # Build 14 months newest-to-oldest: older months clean/refactor, newest months heavy bug+churn
    for m in range(14):
        year = 2025 + (m // 12)
        month = (m % 12) + 1
        is_recent_heavy = m >= 10
        commits.append({
            "hash": f"{m:040x}",
            "author_name": "Solo" if is_recent_heavy else f"Dev{m % 3}",
            "author_hash": "aaa111" if is_recent_heavy else f"h{m % 3}",
            "datetime": f"{year:04d}-{month:02d}-15T12:00:00Z",
            "message": "fix crash #10" if is_recent_heavy else "refactor cleanup",
            "insertions": 2500 if is_recent_heavy else 40,
            "deletions": 1200 if is_recent_heavy else 10,
            "is_defect_fix": is_recent_heavy,
            "is_refactor": not is_recent_heavy,
        })
    # Extra same-month commit on newest period to trigger single-author >=2 commits penalty
    commits.insert(0, {
        **commits[0],
        "hash": "f" * 40,
        "datetime": commits[0]["datetime"],
    })

    # Reverse so newest-first order matches GitHistoryMiner
    newest_first = list(reversed(commits))
    res = RiskEvolutionEngine.compute_evolution(newest_first, {}, {}, {})

    assert len(res["timeline"]) == 12
    assert res["overall_trend"] == "INCREASING"
    assert len(res["significant_shifts"]) >= 1
    assert res["timeline"][-1]["score_type"] == "PERIOD_VELOCITY"
