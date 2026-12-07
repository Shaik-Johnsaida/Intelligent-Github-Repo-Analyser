import networkx as nx
from app.intelligence.graph_helpers import (
    add_dependency_and_cochange_edges,
    add_source_nodes,
    compute_blast_radius_entry,
    graph_risk_level,
)
from app.static_analysis.language_detector import LanguageDetector


class RiskPropagationGraphEngine:
    """
    Constructs dependency and co-change propagation graphs exclusively for executable source components.
    Strictly separates a component's intrinsic risk from its downstream propagation blast radius.
    """

    @staticmethod
    def _level(score: float) -> str:
        return graph_risk_level(score)

    @classmethod
    def build_graph(
        cls,
        files_list: list[dict],
        ast_data: dict,
        co_changes: dict,
        file_churn: dict,
    ) -> dict:
        G = nx.DiGraph()
        source_files = [
            f for f in files_list if f.get("is_source_code", LanguageDetector.is_source_code(f["path"]))
        ]
        add_source_nodes(G, source_files, ast_data, file_churn)
        add_dependency_and_cochange_edges(G, ast_data, co_changes)

        nodes = [
            {
                "id": n,
                "name": data.get("name", n),
                "path": n,
                "type": data.get("type", "source_module"),
                "risk_score": data.get("intrinsic_risk_score", 10.0),
                "risk_level": data.get("risk_level", "LOW"),
                "complexity": data.get("complexity", 1),
                "churn": data.get("churn", 0),
                "direct_dependencies_count": G.in_degree(n),
                "direct_dependents_count": G.out_degree(n),
            }
            for n, data in G.nodes(data=True)
        ]

        edges = [
            {
                "source": u,
                "target": v,
                "relationship_type": data.get("relationship_type", "AST_DEPENDENCY"),
                "weight": data.get("weight", 1.0),
                "evidence": data.get("evidence", ""),
            }
            for u, v, data in G.edges(data=True)
        ]

        blast_radius_summary = [
            entry
            for top_node in nodes
            if (entry := compute_blast_radius_entry(G, top_node)) is not None
        ]
        blast_radius_summary.sort(
            key=lambda x: (x["propagation_impact_score"], x["intrinsic_risk_score"]),
            reverse=True,
        )

        return {
            "nodes": nodes,
            "edges": edges,
            "blast_radius_summary": blast_radius_summary[:10],
        }
