import networkx as nx
from app.intelligence.graph_edge_helpers import add_dependency_and_cochange_edges
from app.intelligence.graph_helpers import (
    add_source_nodes,
    compute_blast_radius_entry,
    graph_risk_level,
)


def test_graph_helpers_build_nodes_edges_and_blast_radius():
    assert graph_risk_level(76.0) == "CRITICAL"
    assert graph_risk_level(52.0) == "HIGH"
    assert graph_risk_level(28.0) == "MEDIUM"
    assert graph_risk_level(5.0) == "LOW"

    G = nx.DiGraph()
    source_files = [{"path": "app/core.py"}, {"path": "app/api.py"}]
    ast_data = {
        "app/core.py": {"cyclomatic_complexity": 10, "imports": []},
        "app/api.py": {"cyclomatic_complexity": 8, "imports": ["app.core"]},
    }
    file_churn = {
        "app/core.py": {"commits": 5, "defect_fixes": 2},
        "app/api.py": {"commits": 2, "defect_fixes": 0},
    }
    add_source_nodes(G, source_files, ast_data, file_churn)
    add_dependency_and_cochange_edges(G, ast_data, {"app/core.py": {"app/api.py": 3}})

    assert G.has_edge("app/core.py", "app/api.py")
    entry = compute_blast_radius_entry(G, {"path": "app/core.py", "risk_score": 55.0})
    assert entry is not None
    assert "app/api.py" in entry["direct_affected"]
    assert compute_blast_radius_entry(G, {"path": "missing.py", "risk_score": 10.0}) is None
