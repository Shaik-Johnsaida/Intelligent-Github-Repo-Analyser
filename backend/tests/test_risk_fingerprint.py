from app.intelligence.risk_fingerprint import RiskFingerprintEngine


def test_risk_fingerprint_sparse_history_fallback():
    files = [{"path": "app/main.py", "language": "Python", "loc": 40, "is_source_code": True}]
    ast_data = {"app/main.py": {"cyclomatic_complexity": 2, "technical_debt_score": 5.0}}
    git_data = {"has_sufficient_history": False, "total_commits": 1, "file_churn": {}}
    dep_data = {"total_dependencies": 2, "manifests_found": ["requirements.txt"], "dependencies": {"fastapi": "*"}}
    test_data = {"has_tests": False, "protection_ratio": 0.0, "total_source_files": 1, "total_test_files": 0}
    ownership_data = {"overall_concentration_score": 20.0, "critical_concentrated_modules": [], "modules": [{}]}

    fp = RiskFingerprintEngine.generate_fingerprint(files, ast_data, git_data, dep_data, test_data, ownership_data)

    assert fp["confidence"] == "INSUFFICIENT_EVIDENCE"
    assert fp["dimensions"]["defect"]["score"] == 15.0
    assert fp["dimensions"]["change_volatility"]["score"] == 10.0
    assert fp["dimensions"]["test"]["score"] == 85.0
    assert 0.0 <= fp["overall_score"] <= 100.0


def test_risk_fingerprint_weighted_fusion_exact():
    files = [
        {"path": f"src/mod_{i}.py", "language": "Python", "loc": 120, "is_source_code": True}
        for i in range(12)
    ]
    ast_data = {
        f["path"]: {"cyclomatic_complexity": 20 if i < 4 else 4, "technical_debt_score": 50 if i < 4 else 10}
        for i, f in enumerate(files)
    }
    git_data = {
        "has_sufficient_history": True,
        "total_commits": 40,
        "file_churn": {
            "src/mod_0.py": {"commits": 12, "added": 400, "deleted": 150, "defect_fixes": 6},
            "src/mod_1.py": {"commits": 8, "added": 200, "deleted": 80, "defect_fixes": 2},
        },
        "defect_classification_summary": {"method": "Regex", "verified_issue_fixes_count": 3},
    }
    dep_data = {"total_dependencies": 25, "manifests_found": ["pyproject.toml"], "dependencies": {"pydantic": "2"}}
    test_data = {"has_tests": True, "protection_ratio": 60.0, "total_source_files": 12, "total_test_files": 7}
    ownership_data = {
        "overall_concentration_score": 50.0,
        "critical_concentrated_modules": ["src"],
        "modules": [{"module_path": "src"}],
    }

    fp = RiskFingerprintEngine.generate_fingerprint(files, ast_data, git_data, dep_data, test_data, ownership_data)
    expected = round(sum(d["score"] * fp["weights"][d["name"]] for d in fp["dimensions"].values()), 1)

    assert fp["confidence"] == "HIGH"
    assert fp["overall_score"] == expected
    assert fp["overall_level"] == RiskFingerprintEngine._level(expected)
