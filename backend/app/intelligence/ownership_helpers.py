from collections import defaultdict
from pathlib import Path

from app.intelligence.ownership_module_helpers import (
    evaluate_module_concentration,
    safe_display_name,
    short_hash,
)
from app.static_analysis.language_detector import LanguageDetector

__all__ = [
    "short_hash",
    "safe_display_name",
    "group_module_modifications",
    "evaluate_module_concentration",
    "build_contributors_summary",
]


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
