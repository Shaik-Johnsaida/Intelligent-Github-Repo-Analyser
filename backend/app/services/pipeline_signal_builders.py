from pathlib import Path


def build_file_signals(
    lang_data: dict,
    ast_data: dict,
    git_data: dict,
    test_data: dict,
    ownership_data: dict,
    graph_data: dict,
    fix_priorities: list[dict],
) -> list[dict]:
    """Builds compact per-file risk feature dictionaries for immutable snapshots."""
    source_files = lang_data.get("source_files", [])
    file_churn = git_data.get("file_churn", {})
    protected_set = set(test_data.get("protected_sources", []))
    unprotected_sample = set(test_data.get("unprotected_sources_sample", []))
    critical_modules = set(ownership_data.get("critical_concentrated_modules", []))
    module_top_share = {
        m["module_path"]: float(m.get("top_contributor_share", 0.0))
        for m in ownership_data.get("modules", [])
    }
    node_map = {n["path"]: n for n in graph_data.get("nodes", [])}
    fix_map = {it["target_path"]: float(it.get("risk_score", 0.0)) for it in fix_priorities}

    signals: list[dict] = []
    for f in source_files:
        path = f["path"]
        ast_info = ast_data.get(path, {})
        churn_info = file_churn.get(path, {})
        complexity = int(ast_info.get("cyclomatic_complexity", 1))
        tech_debt = float(ast_info.get("technical_debt_score", 0.0))
        commits = int(churn_info.get("commits", 0))
        bug_fixes = int(churn_info.get("defect_fixes", 0))
        has_test = path in protected_set or (
            bool(test_data.get("has_tests")) and path not in unprotected_sample and not protected_set
        )
        mod_name = Path(path).parent.as_posix()
        mod_name = "root" if mod_name == "." else mod_name
        top_owner_share = module_top_share.get(mod_name, 0.0)
        node_info = node_map.get(path, {})
        intrinsic_risk = float(node_info.get("risk_score", 0.0))
        dependents = int(node_info.get("direct_dependents_count", 0))

        fp_score = fix_map.get(path)
        if fp_score is None:
            is_concentrated = mod_name in critical_modules
            s_defect = min(30.0, bug_fixes * 10.0)
            s_debt = min(25.0, (complexity * 1.0) + (tech_debt * 0.2))
            s_churn = min(20.0, commits * 2.0)
            s_dep = min(15.0, dependents * 3.0)
            s_gap = (6.0 if not has_test else 0.0) + (4.0 if is_concentrated else 0.0)
            fp_score = round(min(100.0, s_defect + s_debt + s_churn + s_dep + s_gap), 1)

        signals.append({
            "path": path,
            "fix_priority_score": fp_score,
            "intrinsic_risk": intrinsic_risk,
            "complexity": complexity,
            "commit_count": commits,
            "bug_fix_count": bug_fixes,
            "has_test": has_test,
            "top_owner_share": round(top_owner_share, 1),
        })

    return signals


def select_precomputed_paths(fix_priorities: list[dict], source_files: list[dict], limit: int = 100) -> list[str]:
    paths: list[str] = []
    seen: set[str] = set()
    for item in fix_priorities:
        p = item["target_path"]
        if p not in seen:
            seen.add(p)
            paths.append(p)
    for f in source_files:
        if len(paths) >= limit:
            break
        p = f["path"]
        if p not in seen:
            seen.add(p)
            paths.append(p)
    return paths[:limit]
