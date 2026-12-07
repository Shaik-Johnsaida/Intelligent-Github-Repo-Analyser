import json
from app.intelligence.ownership_risk import OwnershipRiskEngine, _safe_display_name, _short_hash


def test_ownership_risk_identifies_critical_silo_and_hides_emails():
    author_file_mods = {
        "hash_alice": {"billing/engine.py": 18, "README.md": 5},
        "hash_bob": {"billing/engine.py": 2},
    }
    author_stats = {
        "hash_alice": {"name": "alice@secret.org", "contributor_id": "id_alice", "commits": 18, "added": 500, "deleted": 100},
        "hash_bob": {"name": "Bob", "contributor_id": "id_bob", "commits": 2, "added": 30, "deleted": 10},
    }
    ast_data = {"billing/engine.py": {"cyclomatic_complexity": 35}}
    file_churn = {"billing/engine.py": {"commits": 25}}

    res = OwnershipRiskEngine.analyze_ownership(author_file_mods, author_stats, file_churn, ast_data)

    assert "billing" in res["critical_concentrated_modules"]
    assert res["modules"][0]["knowledge_concentration_risk"] == "CRITICAL"
    assert "@" not in json.dumps(res)
    assert _safe_display_name("x@y.com", {"name": "x@y.com"}).startswith("Contributor-")
    assert len(_short_hash("alice@example.com")) == 12
