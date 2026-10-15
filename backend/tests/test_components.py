import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.repository_mining.cloner import RepositoryCloner
from app.static_analysis.complexity import ComplexityCalculator
from app.static_analysis.ast_analyzer import ASTAnalyzer
from app.contract_analysis.consistency_checker import ContractConsistencyChecker
from app.intelligence.change_impact import ChangeImpactEngine
from app.intelligence.risk_fingerprint import RiskFingerprintEngine

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_cloner_url_parsing():
    owner, name, is_local = RepositoryCloner.parse_repo_identifier("https://github.com/torvalds/linux.git")
    assert owner == "torvalds"
    assert name == "linux"
    assert is_local is False

def test_complexity_calculator():
    code = """
def sample_logic(a, b):
    if a > 0:
        for i in range(10):
            if b % 2 == 0:
                print(i)
    return True
"""
    res = ComplexityCalculator.calculate_file_complexity(code, "Python")
    assert res["cyclomatic_complexity"] >= 4
    assert res["loc"] > 0
    assert 0 <= res["technical_debt_score"] <= 100

def test_ast_analyzer_python():
    code = """
import os
from math import sqrt

class Calculator:
    def compute(self, x):
        if x > 0:
            return sqrt(x)
        return 0
"""
    res = ASTAnalyzer.analyze_python_file(code, "calc.py")
    assert "Calculator" in res["classes"]
    assert "compute" in res["functions"]
    assert any("math" in imp for imp in res["imports"])

def test_change_impact_insufficient_history():
    res = ChangeImpactEngine.predict_impact(
        target_file="app/main.py",
        file_churn={},
        co_changes={},
        ast_data={},
        test_info={},
        has_sufficient_history=False
    )
    assert res["confidence"] == "INSUFFICIENT_EVIDENCE"
    assert res["estimated_change_scope"] == "ISOLATED"

def test_risk_fingerprint_structure():
    files = [{"path": "main.py", "language": "Python", "loc": 50}]
    ast_data = {"main.py": {"cyclomatic_complexity": 5, "technical_debt_score": 20}}
    git_data = {"has_sufficient_history": True, "file_churn": {"main.py": {"commits": 10, "added": 100, "deleted": 10, "defect_fixes": 2}}}
    dep_data = {"total_dependencies": 4, "dependency_risk_score": 15.0}
    test_data = {"test_risk_score": 30.0, "test_level": "LOW", "has_tests": True, "protection_ratio": 75.0}
    ownership_data = {"overall_concentration_score": 40.0, "concentration_level": "MEDIUM", "critical_concentrated_modules": []}

    fp = RiskFingerprintEngine.generate_fingerprint(
        files, ast_data, git_data, dep_data, test_data, ownership_data
    )
    assert "overall_score" in fp
    assert "dimensions" in fp
    assert len(fp["dimensions"]) == 7
    assert fp["overall_level"] in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
