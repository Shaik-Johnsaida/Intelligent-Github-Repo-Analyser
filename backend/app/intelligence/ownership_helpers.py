import hashlib
from collections import defaultdict
from pathlib import Path
from app.static_analysis.language_detector import LanguageDetector


def short_hash(value: str) -> str:
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()[:12]


def safe_display_name(author_key: str, stats_entry: dict) -> str:
    """Returns contributor name without exposing raw email addresses."""
    raw_name = (stats_entry.get("name") or "").strip()
    if raw_name and "@" not in raw_name:
        return raw_name
    short_id = stats_entry.get("contributor_id") or short_hash(author_key)
    return f"Contributor-{short_id[:6]}"


def group_module_modifications(author_file_mods: dict) -> tuple[dict, dict]:
    module_author_mods: dict = defaultdict(lambda: defaultdict(int))
    module_total_mods: dict = defaultdict(int)
    for author_key, file_counts in author_file_mods.items():
        for file_path, count in file_counts.items():
            if not LanguageDetector.is_source_code(file_path):
                continue
            mod_name = Path(file_path).parent.as_posix()
            if mod_name == ".":
                mod_name = "root"
            module_author_mods[mod_name][author_key] += count
            module_total_mods[mod_name] += count
    return module_author_mods, module_total_mods


def evaluate_module_concentration(
    mod_name: str,
    author_counts: dict,
    total: int,
    author_stats: dict,
    file_churn: dict,
    ast_data: dict,
) -> dict:
    shares: dict[str, float] = {}
    for author_key, cnt in author_counts.items():
        display_name = safe_display_name(author_key, author_stats.get(author_key, {}))
        shares[display_name] = round(shares.get(display_name, 0.0) + (cnt / total) * 100, 1)

    top_author = max(shares, key=lambda k: shares[k])
    top_share = shares[top_author]
    hhi = sum((s / 100.0) ** 2 for s in shares.values()) * 100.0

    mod_dir = mod_name if mod_name != "root" else "."
    mod_files = [
        f for f in ast_data
        if Path(f).parent.as_posix() == mod_dir and LanguageDetector.is_source_code(f)
    ]
    mod_complexity = sum(ast_data[f].get("cyclomatic_complexity", 1) for f in mod_files)
    mod_churn = sum(file_churn.get(f, {}).get("commits", 0) for f in mod_files)

    if mod_complexity > 30 or mod_churn > 20:
        criticality = "CRITICAL"
    elif mod_complexity > 15 or mod_churn > 10:
        criticality = "HIGH"
    elif mod_churn > 5:
        criticality = "MEDIUM"
    else:
        criticality = "LOW"

    if top_share >= 75.0 and criticality in ("HIGH", "CRITICAL"):
        concentration_risk = "CRITICAL"
    elif top_share >= 60.0 and criticality in ("HIGH", "CRITICAL", "MEDIUM"):
        concentration_risk = "HIGH"
    elif top_share >= 50.0:
        concentration_risk = "MEDIUM"
    else:
        concentration_risk = "LOW"

    return {
        "module_path": mod_name,
        "criticality": criticality,
        "top_contributor": top_author,
        "top_contributor_share": top_share,
        "module_hhi": round(hhi, 1),
        "knowledge_concentration_risk": concentration_risk,
        "contributors": shares,
        "evidence": [
            f"Primary contributor ({top_author}) holds {top_share}% of modification history.",
            f"Module criticality is {criticality} (complexity: {mod_complexity}, revisions: {mod_churn}).",
            f"Module Herfindahl-Hirschman Index is {round(hhi, 1)}/100.",
        ],
    }


def build_contributors_summary(author_stats: dict) -> list[dict]:
    total_commits_all = sum(s["commits"] for s in author_stats.values()) or 1
    summary = [
        {
            "name": safe_display_name(author_key, s),
            "contributor_id": s.get("contributor_id") or short_hash(author_key),
            "commit_count": s["commits"],
            "commit_percentage": round((s["commits"] / total_commits_all) * 100, 1),
            "lines_added": s["added"],
            "lines_deleted": s["deleted"],
        }
        for author_key, s in author_stats.items()
    ]
    summary.sort(key=lambda x: x["commit_count"], reverse=True)
    return summary
