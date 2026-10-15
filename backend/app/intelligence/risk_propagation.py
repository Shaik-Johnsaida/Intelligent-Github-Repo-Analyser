import networkx as nx
from pathlib import Path
from app.static_analysis.language_detector import LanguageDetector

class RiskPropagationGraphEngine:
    """
    Constructs dependency and co-change propagation graphs exclusively for executable source components.
    Strictly separates a component's intrinsic risk from its downstream propagation blast radius.
    """

    @staticmethod
    def _level(score: float) -> str:
        if score >= 75.0:
            return "CRITICAL"
        if score >= 50.0:
            return "HIGH"
        if score >= 25.0:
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

        # Filter: Only add executable source code files as graph nodes (P0.2 & P0.5)
        source_files = [f for f in files_list if f.get("is_source_code", LanguageDetector.is_source_code(f["path"]))]

        for f in source_files:
            path = f["path"]
            c_info = file_churn.get(path, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
            ast_info = ast_data.get(path, {})
            complexity = ast_info.get("cyclomatic_complexity", 1)
            commits = c_info.get("commits", 0)
            defects = c_info.get("defect_fixes", 0)

            # Intrinsic Risk Score: Complexity + local defect history + local churn
            intrinsic_score = min(100.0, round(
                min(complexity * 1.5, 35.0) +
                min(commits * 2.0, 30.0) +
                min(defects * 8.0, 35.0),
                1
            ))

            G.add_node(
                path,
                name=Path(path).name,
                path=path,
                type="source_module",
                intrinsic_risk_score=intrinsic_score,
                risk_level=cls._level(intrinsic_score),
                complexity=complexity,
                churn=commits
            )

        # Add edges: Directed edge u -> v means "Risk in u propagates downstream to v" (i.e. v imports u)
        # 1. AST Imports: if path imports target_path, then target_path propagates to path
        for path, a_info in ast_data.items():
            if not G.has_node(path):
                continue
            for imp in a_info.get("imports", []):
                imp_stem = imp.split(".")[-1]
                for target_path in G.nodes:
                    if target_path != path and Path(target_path).stem == imp_stem:
                        # target_path is imported by path -> changes in target_path propagate to path
                        G.add_edge(
                            target_path, path,
                            relationship_type="AST_DEPENDENCY",
                            weight=1.0,
                            evidence=f"Module '{path}' statically imports '{target_path}'; modifications propagate to '{path}'"
                        )

        # Add edges: 2. Co-Change relationships (bidirectional mutual co-modification)
        for f1, targets in co_changes.items():
            if not G.has_node(f1):
                continue
            for f2, count in targets.items():
                if G.has_node(f2) and count >= 2:
                    weight = round(min(3.0, count * 0.3), 1)
                    G.add_edge(
                        f1, f2,
                        relationship_type="CO_CHANGE",
                        weight=weight,
                        evidence=f"Historically co-modified across {count} commits"
                    )
                    G.add_edge(
                        f2, f1,
                        relationship_type="CO_CHANGE",
                        weight=weight,
                        evidence=f"Historically co-modified across {count} commits"
                    )

        # Format nodes and calculate propagation impact
        nodes = []
        for n, data in G.nodes(data=True):
            # In propagation graph:
            # successors(n) = modules that n propagates to (downstream dependents)
            # predecessors(n) = modules that propagate to n (upstream dependencies)
            downstream_count = G.out_degree(n)
            upstream_count = G.in_degree(n)
            nodes.append({
                "id": n,
                "name": data.get("name", n),
                "path": n,
                "type": data.get("type", "source_module"),
                "risk_score": data.get("intrinsic_risk_score", 10.0),
                "risk_level": data.get("risk_level", "LOW"),
                "complexity": data.get("complexity", 1),
                "churn": data.get("churn", 0),
                "direct_dependencies_count": upstream_count,
                "direct_dependents_count": downstream_count
            })

        edges = []
        for u, v, data in G.edges(data=True):
            edges.append({
                "source": u,
                "target": v,
                "relationship_type": data.get("relationship_type", "AST_DEPENDENCY"),
                "weight": data.get("weight", 1.0),
                "evidence": data.get("evidence", "")
            })

        # Calculate blast radius: STRICTLY separate intrinsic risk from propagation impact (P0.5, P1.4)
        blast_radius_summary = []
        for top_node in nodes:
            target = top_node["path"]
            if not G.has_node(target):
                continue

            # Downstream direct dependents and transitive descendants
            direct_affected = list(G.successors(target))
            potential_descendants = list(nx.descendants(G, target))
            high_risk_dependents = [d for d in potential_descendants if G.nodes[d].get("intrinsic_risk_score", 0) >= 50]

            descendant_count = len(potential_descendants)
            direct_count = len(direct_affected)

            # Continuous, non-saturating propagation impact scoring (P1.4)
            if descendant_count == 0 and direct_count == 0:
                scope = "ISOLATED"
                prop_impact_score = 0.0
            else:
                if descendant_count <= 2:
                    scope = "LOCAL"
                elif descendant_count <= 6:
                    scope = "MODERATE"
                else:
                    scope = "EXTENSIVE"

                # Sublinear exponential normalization prevents artificial 100/100 saturation
                comb_factor = (direct_count * 2.0) + (descendant_count * 0.8) + (len(high_risk_dependents) * 1.5)
                import math
                prop_impact_score = round(min(100.0, 100.0 * (1.0 - math.exp(-comb_factor / 18.0))), 1)

            blast_radius_summary.append({
                "target_file": target,
                "intrinsic_risk_score": top_node["risk_score"],
                "propagation_impact_score": prop_impact_score,
                "scope_estimate": scope,
                "direct_affected": direct_affected[:6],
                "potentially_affected": potential_descendants[:10],
                "high_risk_dependents": high_risk_dependents[:5],
                "explanation": (
                    f"Component '{target}' has an intrinsic risk of {top_node['risk_score']}/100. "
                    f"Downstream propagation impact is {prop_impact_score}/100 with {scope.lower()} scope "
                    f"({direct_count} direct dependents, {descendant_count} transitive descendants)."
                )
            })

        # Rank blast radius summary by propagation impact score, then intrinsic risk
        blast_radius_summary.sort(key=lambda x: (x["propagation_impact_score"], x["intrinsic_risk_score"]), reverse=True)

        return {
            "nodes": nodes,
            "edges": edges,
            "blast_radius_summary": blast_radius_summary[:10]
        }
