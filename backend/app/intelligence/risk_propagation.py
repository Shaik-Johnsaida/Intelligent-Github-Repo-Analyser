import networkx as nx
from pathlib import Path

class RiskPropagationGraphEngine:
    """Constructs dependency and co-change propagation graphs and computes potential blast radius."""

    @staticmethod
    def _level(score: float) -> str:
        if score >= 75:
            return "CRITICAL"
        if score >= 50:
            return "HIGH"
        if score >= 25:
            return "MEDIUM"
        return "LOW"

    @classmethod
    def build_graph(
        cls,
        files_list: list[dict],
        ast_data: dict,
        co_changes: dict,
        file_churn: dict
    ) -> dict:
        G = nx.DiGraph()

        # Add nodes for each file
        for f in files_list:
            path = f["path"]
            if path.endswith((".png", ".jpg", ".svg", ".ico", ".lock")):
                continue

            c_info = file_churn.get(path, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
            ast_info = ast_data.get(path, {})
            complexity = ast_info.get("cyclomatic_complexity", 1)

            # Node risk score: complexity + churn + defects
            score = min(100.0, round(complexity * 1.5 + c_info["commits"] * 2.0 + c_info["defect_fixes"] * 8.0, 1))

            G.add_node(
                path,
                name=Path(path).name,
                path=path,
                type="file",
                risk_score=score,
                risk_level=cls._level(score),
                complexity=complexity,
                churn=c_info["commits"]
            )

        # Add edges: 1. AST Imports
        for path, a_info in ast_data.items():
            if not G.has_node(path):
                continue
            for imp in a_info.get("imports", []):
                # Search if any file matches this import
                imp_stem = imp.split(".")[-1]
                for target_path in G.nodes:
                    if target_path != path and Path(target_path).stem == imp_stem:
                        G.add_edge(
                            path, target_path,
                            relationship_type="AST_IMPORT",
                            weight=1.0,
                            evidence=f"File '{path}' imports '{imp}' from '{target_path}'"
                        )

        # Add edges: 2. Co-Change relationships
        for f1, targets in co_changes.items():
            if not G.has_node(f1):
                continue
            for f2, count in targets.items():
                if G.has_node(f2) and count >= 2:
                    weight = round(min(5.0, count * 0.5), 1)
                    G.add_edge(
                        f1, f2,
                        relationship_type="CO_CHANGE",
                        weight=weight,
                        evidence=f"Historically co-modified together across {count} commits"
                    )

        # Format nodes and edges for JSON
        nodes = []
        for n, data in G.nodes(data=True):
            in_deg = G.in_degree(n)
            out_deg = G.out_degree(n)
            nodes.append({
                "id": n,
                "name": data.get("name", n),
                "path": n,
                "type": data.get("type", "file"),
                "risk_score": data.get("risk_score", 10.0),
                "risk_level": data.get("risk_level", "LOW"),
                "complexity": data.get("complexity", 1),
                "churn": data.get("churn", 0),
                "direct_dependencies_count": out_deg,
                "direct_dependents_count": in_deg
            })

        edges = []
        for u, v, data in G.edges(data=True):
            edges.append({
                "source": u,
                "target": v,
                "relationship_type": data.get("relationship_type", "AST_IMPORT"),
                "weight": data.get("weight", 1.0),
                "evidence": data.get("evidence", "")
            })

        # Calculate blast radius for high-risk nodes
        blast_radius_summary = []
        sorted_nodes = sorted(nodes, key=lambda x: x["risk_score"], reverse=True)[:5]
        for top_node in sorted_nodes:
            target = top_node["path"]
            direct_affected = list(G.predecessors(target)) if G.has_node(target) else []
            potential_descendants = list(nx.descendants(G, target))[:8] if G.has_node(target) else []

            blast_radius_summary.append({
                "target_file": target,
                "risk_score": top_node["risk_score"],
                "direct_affected": direct_affected[:6],
                "potentially_affected": potential_descendants,
                "high_risk_dependents": [d for d in potential_descendants if G.nodes[d].get("risk_score", 0) >= 50],
                "scope_estimate": "EXTENSIVE" if len(potential_descendants) > 5 else "MODERATE"
            })

        return {
            "nodes": nodes,
            "edges": edges,
            "blast_radius_summary": blast_radius_summary
        }
