from app.intelligence.fix_priority import FixPriorityEngine


def test_fix_priority_ranking_filters_trivial_and_scores_critical():
    files = [
        {"path": "app/critical_core.py", "loc": 450, "is_source_code": True},
        {"path": "app/trivial.py", "loc": 10, "is_source_code": True},
        {"path": "README.md", "loc": 100, "is_source_code": False},
    ]
    ast_data = {
        "app/critical_core.py": {"cyclomatic_complexity": 32, "technical_debt_score": 70, "loc": 450},
        "app/trivial.py": {"cyclomatic_complexity": 1, "technical_debt_score": 2, "loc": 10},
    }
    file_churn = {
        "app/critical_core.py": {"commits": 12, "added": 500, "deleted": 200, "defect_fixes": 4},
        "app/trivial.py": {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0},
    }
    test_data = {"unprotected_sources_sample": ["app/critical_core.py"]}
    ownership = {"critical_concentrated_modules": ["app"]}
    graph = {"nodes": [{"path": "app/critical_core.py", "direct_dependents_count": 4}]}

    ranked = FixPriorityEngine.prioritize(files, ast_data, file_churn, test_data, ownership, graph)

    assert len(ranked) == 1
    top = ranked[0]
    assert top["rank"] == 1
    assert top["target_path"] == "app/critical_core.py"
    assert top["priority"] == "CRITICAL"
    assert top["remediation_effort"] == "HIGH"
    assert top["risk_reduction_potential"] > 0
    assert top["post_remediation_score"] < top["risk_score"]
    assert "regression tests" in top["recommended_investigation"]


def test_fix_priority_excludes_low_risk_tested_files_even_with_commits():
    files = [
        {"path": "app/healthy.py", "loc": 60, "is_source_code": True},
        {"path": "app/untested_small.py", "loc": 35, "is_source_code": True},
        {"path": "app/complex_low_churn.py", "loc": 80, "is_source_code": True},
    ]
    ast_data = {
        "app/healthy.py": {"cyclomatic_complexity": 8, "technical_debt_score": 15, "loc": 60},
        "app/untested_small.py": {"cyclomatic_complexity": 4, "technical_debt_score": 10, "loc": 35},
        "app/complex_low_churn.py": {"cyclomatic_complexity": 17, "technical_debt_score": 25, "loc": 80},
    }
    file_churn = {
        "app/healthy.py": {"commits": 5, "added": 40, "deleted": 10, "defect_fixes": 0},
        "app/untested_small.py": {"commits": 1, "added": 10, "deleted": 0, "defect_fixes": 0},
        "app/complex_low_churn.py": {"commits": 1, "added": 20, "deleted": 0, "defect_fixes": 0},
    }
    ranked = FixPriorityEngine.prioritize(
        files,
        ast_data,
        file_churn,
        {"unprotected_sources_sample": ["app/untested_small.py"]},
        {"critical_concentrated_modules": []},
        {"nodes": []},
    )
    paths = [item["target_path"] for item in ranked]
    assert "app/healthy.py" not in paths
    assert "app/untested_small.py" in paths
    assert "app/complex_low_churn.py" in paths
