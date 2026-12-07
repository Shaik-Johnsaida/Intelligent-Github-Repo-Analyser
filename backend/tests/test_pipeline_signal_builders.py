from app.services.pipeline_signal_builders import build_file_signals, select_precomputed_paths


def test_pipeline_signal_builders_produce_sorted_paths_and_signals():
    lang_data = {"source_files": [{"path": "app/a.py"}, {"path": "app/b.py"}]}
    ast_data = {"app/a.py": {"cyclomatic_complexity": 10, "technical_debt_score": 25.0}}
    git_data = {"file_churn": {"app/a.py": {"commits": 4, "defect_fixes": 1}}}
    test_data = {"has_tests": True, "protected_sources": ["app/b.py"], "unprotected_sources_sample": ["app/a.py"]}
    ownership_data = {"critical_concentrated_modules": ["app"], "modules": [{"module_path": "app", "top_contributor_share": 85.0}]}
    graph_data = {"nodes": [{"path": "app/a.py", "risk_score": 50.0, "direct_dependents_count": 2}]}
    fix_priorities = [{"target_path": "app/a.py", "risk_score": 68.5}]

    signals = build_file_signals(lang_data, ast_data, git_data, test_data, ownership_data, graph_data, fix_priorities)
    assert len(signals) == 2
    assert signals[0]["fix_priority_score"] == 68.5
    assert signals[0]["has_test"] is False
    assert select_precomputed_paths(fix_priorities, lang_data["source_files"], limit=2) == ["app/a.py", "app/b.py"]
