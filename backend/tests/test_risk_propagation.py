from app.intelligence.risk_propagation import RiskPropagationGraphEngine


def test_risk_propagation_distinguishes_ast_edges_cochanges_and_blast():
    files = [
        {"path": "core/auth.py", "loc": 150, "is_source_code": True},
        {"path": "api/routes.py", "loc": 120, "is_source_code": True},
        {"path": "cli/tool.py", "loc": 60, "is_source_code": True},
        {"path": "docs/guide.md", "loc": 90, "is_source_code": False},
    ]
    ast_data = {
        "core/auth.py": {"cyclomatic_complexity": 22, "imports": []},
        "api/routes.py": {"cyclomatic_complexity": 8, "imports": ["core.auth"]},
        "cli/tool.py": {"cyclomatic_complexity": 4, "imports": []},
    }
    co_changes = {"core/auth.py": {"cli/tool.py": 3}}
    churn = {"core/auth.py": {"commits": 10, "defect_fixes": 3}}

    graph = RiskPropagationGraphEngine.build_graph(files, ast_data, co_changes, churn)
    node_ids = {n["id"] for n in graph["nodes"]}

    assert "docs/guide.md" not in node_ids
    assert any(e["source"] == "core/auth.py" and e["target"] == "api/routes.py" and e["relationship_type"] == "AST_DEPENDENCY" for e in graph["edges"])
    assert any(e["relationship_type"] == "CO_CHANGE" for e in graph["edges"])

    auth_blast = next(b for b in graph["blast_radius_summary"] if b["target_file"] == "core/auth.py")
    assert auth_blast["scope_estimate"] in ("LOCAL", "MODERATE", "EXTENSIVE")
    assert auth_blast["propagation_impact_score"] > 0.0
