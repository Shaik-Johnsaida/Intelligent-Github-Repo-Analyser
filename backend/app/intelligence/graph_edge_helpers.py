from pathlib import Path
import networkx as nx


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
