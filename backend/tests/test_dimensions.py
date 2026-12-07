from app.intelligence.fingerprint_dimensions import (
    risk_level,
    score_defect_dimension,
    score_dependency_dimension,
    score_socio_technical_dimension,
    score_structural_dimension,
    score_technical_debt_dimension,
    score_test_dimension,
    score_volatility_dimension,
)


def test_risk_level_thresholds():
    assert risk_level(80.0) == "CRITICAL"
    assert risk_level(55.0) == "HIGH"
    assert risk_level(30.0) == "MEDIUM"
    assert risk_level(10.0) == "LOW"


def test_all_seven_dimensions_produce_valid_bounds():
    source_files = [{"path": "app/a.py", "loc": 100}, {"path": "app/b.py", "loc": 50}]
    source_ast = {
        "app/a.py": {"cyclomatic_complexity": 18, "technical_debt_score": 45},
        "app/b.py": {"cyclomatic_complexity": 4, "technical_debt_score": 10},
    }
    git_data = {
        "has_sufficient_history": True,
        "total_commits": 10,
        "file_churn": {"app/a.py": {"commits": 6, "defect_fixes": 2, "added": 120, "deleted": 30}},
    }
    test_data = {"has_tests": True, "protection_ratio": 50.0, "total_source_files": 2, "total_test_files": 1}
    dep_data = {"total_dependencies": 20, "manifests_found": ["requirements.txt"], "dependencies": {"fastapi": "requirements.txt"}}
    ownership_data = {"overall_concentration_score": 45.0, "critical_concentrated_modules": ["app"], "modules": [{"module_path": "app"}]}

    dims = [
        score_structural_dimension(source_files, source_ast, 150),
        score_technical_debt_dimension(source_files, source_ast),
        score_defect_dimension(git_data, test_data, 150),
        score_volatility_dimension(git_data, 2, 150),
        score_test_dimension(test_data, 2),
        score_dependency_dimension(dep_data),
        score_socio_technical_dimension(ownership_data),
    ]
    for d in dims:
        assert 0.0 <= d["score"] <= 100.0
        assert d["level"] in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        assert d["evidence"]
