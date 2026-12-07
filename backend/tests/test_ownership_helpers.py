from app.intelligence.ownership_helpers import (
    build_contributors_summary,
    group_module_modifications,
    safe_display_name,
    short_hash,
)
from app.intelligence.ownership_module_helpers import evaluate_module_concentration


def test_ownership_helpers_anonymize_and_score_concentration():
    h = short_hash("dev@example.com")
    assert len(h) == 12
    assert "@" not in safe_display_name("dev@example.com", {"name": "dev@example.com"})
    assert safe_display_name("k1", {"name": "Alice"}) == "Alice"

    author_file_mods = {
        "k1": {"app/main.py": 9, "README.md": 3},
        "k2": {"app/main.py": 1},
    }
    mod_authors, mod_totals = group_module_modifications(author_file_mods)
    assert mod_totals["app"] == 10

    author_stats = {
        "k1": {"name": "Alice", "commits": 9, "added": 100, "deleted": 10},
        "k2": {"name": "Bob", "commits": 1, "added": 20, "deleted": 5},
    }
    mod_info = evaluate_module_concentration(
        "app", mod_authors["app"], mod_totals["app"], author_stats,
        {"app/main.py": {"commits": 25}},
        {"app/main.py": {"cyclomatic_complexity": 35}},
    )
    assert mod_info["top_contributor"] == "Alice"
    assert mod_info["knowledge_concentration_risk"] == "CRITICAL"

    summary = build_contributors_summary(author_stats)
    assert summary[0]["name"] == "Alice"
    assert summary[0]["commit_percentage"] == 90.0
