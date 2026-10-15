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
from app.intelligence.risk_propagation import RiskPropagationGraphEngine
from app.intelligence.ownership_risk import OwnershipRiskEngine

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

def test_risk_fingerprint_calibration():
    # 114 dependencies should not yield 100/100 saturation
    files = [{"path": "app/service.py", "language": "Python", "loc": 500, "is_source_code": True}]
    ast_data = {"app/service.py": {"cyclomatic_complexity": 8, "technical_debt_score": 25}}
    git_data = {
        "has_sufficient_history": True,
        "total_commits": 100,
        "file_churn": {"app/service.py": {"commits": 15, "added": 200, "deleted": 50, "defect_fixes": 4}}
    }
    dep_data = {"total_dependencies": 114, "manifests_found": ["package.json"]}
    test_data = {"test_risk_score": 30.0, "has_tests": True, "protection_ratio": 70.0, "total_source_files": 1}
    ownership_data = {"overall_concentration_score": 45.0, "critical_concentrated_modules": []}

    fp = RiskFingerprintEngine.generate_fingerprint(
        files, ast_data, git_data, dep_data, test_data, ownership_data
    )

    dep_score = fp["dimensions"]["dependency"]["score"]
    assert 50.0 <= dep_score < 75.0, f"Expected non-saturated dep score around ~61, got {dep_score}"
    assert fp["overall_score"] < 80.0, f"Expected non-saturated overall score, got {fp['overall_score']}"

def test_propagation_leaf_isolated():
    # Non-code files filtered; leaf file with 0 descendants has 0 propagation impact and ISOLATED scope
    files = [
        {"path": "README.md", "language": "Markdown", "loc": 100, "is_source_code": False},
        {"path": "src/leaf.py", "language": "Python", "loc": 150, "is_source_code": True}
    ]
    ast_data = {"src/leaf.py": {"cyclomatic_complexity": 20, "imports": []}}
    graph = RiskPropagationGraphEngine.build_graph(files, ast_data, {}, {})

    # README.md must NOT be a node in the propagation graph
    node_paths = [n["path"] for n in graph["nodes"]]
    assert "README.md" not in node_paths

    # leaf.py has 0 dependents -> propagation impact is 0.0, scope ISOLATED
    leaf_blast = next(b for b in graph["blast_radius_summary"] if b["target_file"] == "src/leaf.py")
    assert leaf_blast["propagation_impact_score"] == 0.0
    assert leaf_blast["scope_estimate"] == "ISOLATED"

def test_ownership_hhi_vs_sociotechnical():
    author_file_mods = {
        "dev1@domain.com": {"src/auth.py": 18},
        "dev2@domain.com": {"src/auth.py": 2}
    }
    author_stats = {
        "dev1@domain.com": {"name": "Alice", "commits": 18, "added": 100, "deleted": 10},
        "dev2@domain.com": {"name": "Bob", "commits": 2, "added": 10, "deleted": 2}
    }
    ast_data = {"src/auth.py": {"cyclomatic_complexity": 25, "loc": 300}}
    file_churn = {"src/auth.py": {"commits": 20}}

    res = OwnershipRiskEngine.analyze_ownership(author_file_mods, author_stats, file_churn, ast_data)
    assert res["overall_concentration_score"] > 80.0
    assert "formula_explanation" in res
    assert "socio_technical_risk_score" in res
