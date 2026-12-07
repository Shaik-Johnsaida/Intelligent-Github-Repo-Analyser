import math
from pathlib import Path
import networkx as nx


def graph_risk_level(score: float) -> str:
    if score >= 75.0:
        return "CRITICAL"
    if score >= 50.0:
        return "HIGH"
    if score >= 25.0:
        return "MEDIUM"
    return "LOW"


def add_source_nodes(G: nx.DiGraph, source_files: list[dict], ast_data: dict, file_churn: dict) -> None:
    for f in source_files:
        path = f["path"]
        c_info = file_churn.get(path, {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
        ast_info = ast_data.get(path, {})
        complexity = ast_info.get("cyclomatic_complexity", 1)
        commits = c_info.get("commits", 0)
        defects = c_info.get("defect_fixes", 0)

        intrinsic_score = min(
            100.0,
            round(min(complexity * 1.5, 35.0) + min(commits * 2.0, 30.0) + min(defects * 8.0, 35.0), 1),
        )
        G.add_node(
            path,
            name=Path(path).name,
            path=path,
            type="source_module",
            intrinsic_risk_score=intrinsic_score,
            risk_level=graph_risk_level(intrinsic_score),
            complexity=complexity,
            churn=commits,
        )


def add_dependency_and_cochange_edges(G: nx.DiGraph, ast_data: dict, co_changes: dict) -> None:
    stem_to_paths: dict[str, list[str]] = {}
    for target_path in G.nodes:
        stem_to_paths.setdefault(Path(target_path).stem, []).append(target_path)

    for path, a_info in ast_data.items():
        if not G.has_node(path):
            continue
        for imp in a_info.get("imports", []):
            imp_stem = imp.split(".")[-1]
            for target_path in stem_to_paths.get(imp_stem, []):
                if target_path != path:
                    G.add_edge(
                        target_path,
                        path,
                        relationship_type="AST_DEPENDENCY",
                        weight=1.0,
                        evidence=f"Module '{path}' statically imports '{target_path}'; modifications propagate to '{path}'",
                    )

    for f1, targets in co_changes.items():
        if not G.has_node(f1):
            continue
        for f2, count in targets.items():
            if G.has_node(f2) and count >= 2:
                weight = round(min(3.0, count * 0.3), 1)
                ev = f"Historically co-modified across {count} commits"
                G.add_edge(f1, f2, relationship_type="CO_CHANGE", weight=weight, evidence=ev)
                G.add_edge(f2, f1, relationship_type="CO_CHANGE", weight=weight, evidence=ev)


def compute_blast_radius_entry(G: nx.DiGraph, top_node: dict) -> dict | None:
    target = top_node["path"]
    if not G.has_node(target):
        return None

    direct_affected = list(G.successors(target))
    potential_descendants = list(nx.descendants(G, target))
    high_risk_dependents = [d for d in potential_descendants if G.nodes[d].get("intrinsic_risk_score", 0) >= 50]
    descendant_count = len(potential_descendants)
    direct_count = len(direct_affected)

    if descendant_count == 0 and direct_count == 0:
        scope = "ISOLATED"
        prop_impact_score = 0.0
    else:
        scope = "LOCAL" if descendant_count <= 2 else ("MODERATE" if descendant_count <= 6 else "EXTENSIVE")
        comb_factor = (direct_count * 2.0) + (descendant_count * 0.8) + (len(high_risk_dependents) * 1.5)
        prop_impact_score = round(min(100.0, 100.0 * (1.0 - math.exp(-comb_factor / 18.0))), 1)

    return {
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
        ),
    }
