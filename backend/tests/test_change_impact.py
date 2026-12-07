from app.intelligence.change_impact import ChangeImpactEngine


def test_change_impact_computes_blast_scope_and_factors():
    file_churn = {
        "app/service.py": {"commits": 18, "added": 300, "deleted": 100, "defect_fixes": 3},
        "app/helper.py": {"commits": 5, "added": 40, "deleted": 10, "defect_fixes": 0},
    }
    co_changes = {
        "app/service.py": {"app/helper.py": 4, "app/models.py": 2, "README.md": 5},
    }
    ast_data = {
        "app/service.py": {"cyclomatic_complexity": 18, "imports": []},
        "app/routes.py": {"cyclomatic_complexity": 6, "imports": ["app.service"]},
    }
    test_info = {"test_files": []}

    pred = ChangeImpactEngine.predict_impact(
        target_file="app\\service.py",
        file_churn=file_churn,
        co_changes=co_changes,
        ast_data=ast_data,
        test_info=test_info,
        has_sufficient_history=True,
    )

    assert pred["target_file"] == "app/service.py"
    assert pred["confidence"] == "HIGH"
    assert pred["estimated_change_scope"] == "MODERATE"
    assert "README.md" not in pred["predicted_affected_files"]
    assert "app/routes.py" in pred["predicted_affected_files"]
    assert pred["risk_score"] >= 50.0
    assert pred["risk_level"] in ("HIGH", "CRITICAL")
