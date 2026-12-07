from app.intelligence.ablation import AblationStudyEngine


def test_ablation_rejects_small_dataset_with_leakage_audit():
    files = [{"path": f"app/m{i}.py", "loc": 20, "is_source_code": True} for i in range(8)]
    churn = {f["path"]: {"commits": 2, "added": 10, "deleted": 2, "defect_fixes": 1} for f in files}

    res = AblationStudyEngine.run_ablation(files, {}, churn, {}, {}, {})
    assert res["is_experiment_valid"] is False
    assert res["leakage_audit"]["audit_passed"] is True
    assert "defect_fixes" in res["leakage_audit"]["excluded_features"]


def test_ablation_5fold_cv_runs_without_leakage():
    files = [{"path": f"src/mod_{i}.py", "loc": 80 + i * 5, "is_source_code": True} for i in range(30)]
    ast_data = {
        f["path"]: {
            "cyclomatic_complexity": 25 if i < 12 else 3,
            "loc": 80 + i * 5,
            "functions": ["a", "b"] if i < 12 else ["a"],
            "imports": ["os", "sys", "json"] if i < 12 else ["os"],
        }
        for i, f in enumerate(files)
    }
    file_churn = {
        f["path"]: {
            "commits": 14 if i < 12 else 2,
            "added": 300 if i < 12 else 20,
            "deleted": 100 if i < 12 else 5,
            "defect_fixes": 3 if i < 12 else 0,
        }
        for i, f in enumerate(files)
    }
    ownership = {"overall_concentration_score": 45.0}
    test_data = {"unprotected_sources_sample": [f"src/mod_{i}.py" for i in range(10)]}

    res = AblationStudyEngine.run_ablation(files, ast_data, file_churn, ownership, {}, test_data)

    assert res["is_experiment_valid"] is True
    assert res["sample_size"] == 30
    assert res["positive_labels"] == 12
    assert res["negative_labels"] == 18
    assert len(res["baselines"]) == 2
    assert len(res["ablation_results"]) == 5
    full = res["ablation_results"][-1]
    assert full["model_variant"] == "Full Multi-Signal Model"
    assert len(full["fold_details"]) == 5
    assert 0.0 <= full["brier_score"] <= 1.0
