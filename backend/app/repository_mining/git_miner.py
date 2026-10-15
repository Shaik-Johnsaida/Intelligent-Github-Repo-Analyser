from collections import defaultdict
from datetime import datetime
from pydriller import Repository as PyDrillerRepo
from app.config import settings

DEFECT_KEYWORDS = ("fix", "bug", "issue", "patch", "defect", "error", "fault", "crash", "closes", "resolves")
REFACTOR_KEYWORDS = ("refactor", "cleanup", "clean up", "reorganize", "restructure", "simplify")

class GitHistoryMiner:
    """Mines Git commit history, file churn, co-changes, and defect-fix signals."""

    def __init__(self, repo_path: str, max_commits: int = settings.MAX_COMMITS_TO_ANALYZE):
        self.repo_path = repo_path
        self.max_commits = max_commits

    def mine(self, progress_callback=None) -> dict:
        commits_data = []
        file_churn = defaultdict(lambda: {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
        co_change_counts = defaultdict(lambda: defaultdict(int))
        author_file_mods = defaultdict(lambda: defaultdict(int))
        author_stats = defaultdict(lambda: {"commits": 0, "added": 0, "deleted": 0, "name": "", "email": ""})
        refactor_commits = []

        total_analyzed = 0
        try:
            repo_miner = PyDrillerRepo(
                self.repo_path,
                order="reverse"
            )
            for commit in repo_miner.traverse_commits():
                if total_analyzed >= self.max_commits:
                    break

                total_analyzed += 1
                msg_lower = (commit.msg or "").lower()
                is_defect_fix = any(kw in msg_lower for kw in DEFECT_KEYWORDS)
                is_refactor = any(kw in msg_lower for kw in REFACTOR_KEYWORDS)

                if is_refactor:
                    refactor_commits.append(commit.hash)

                author_email = commit.author.email or "unknown@domain.com"
                author_name = commit.author.name or "Unknown"
                author_stats[author_email]["name"] = author_name
                author_stats[author_email]["email"] = author_email
                author_stats[author_email]["commits"] += 1
                author_stats[author_email]["added"] += commit.insertions
                author_stats[author_email]["deleted"] += commit.deletions

                changed_files = []
                for mod in commit.modified_files:
                    path = mod.new_path or mod.old_path
                    if not path:
                        continue
                    # Standardize slash
                    clean_path = path.replace("\\", "/")
                    changed_files.append(clean_path)

                    file_churn[clean_path]["commits"] += 1
                    file_churn[clean_path]["added"] += mod.added_lines
                    file_churn[clean_path]["deleted"] += mod.deleted_lines
                    if is_defect_fix:
                        file_churn[clean_path]["defect_fixes"] += 1
                    author_file_mods[author_email][clean_path] += 1

                # Calculate pairwise co-changes in this commit
                for i in range(len(changed_files)):
                    for j in range(i + 1, len(changed_files)):
                        f1, f2 = sorted([changed_files[i], changed_files[j]])
                        co_change_counts[f1][f2] += 1

                commits_data.append({
                    "hash": commit.hash,
                    "author_name": author_name,
                    "author_email": author_email,
                    "datetime": commit.committer_date.isoformat(),
                    "message": commit.msg.strip() if commit.msg else "",
                    "insertions": commit.insertions,
                    "deletions": commit.deletions,
                    "files_changed": changed_files,
                    "is_defect_fix": is_defect_fix,
                    "is_refactor": is_refactor
                })

                if progress_callback and total_analyzed % 25 == 0:
                    progress_callback(f"Mining commit history ({total_analyzed} commits)", 25.0)

        except Exception as e:
            # Graceful fallback if git history extraction encounters any anomaly
            pass

        return {
            "total_commits": total_analyzed,
            "commits": commits_data,
            "file_churn": dict(file_churn),
            "co_change_counts": {k: dict(v) for k, v in co_change_counts.items()},
            "author_stats": dict(author_stats),
            "author_file_mods": {k: dict(v) for k, v in author_file_mods.items()},
            "refactor_commits": refactor_commits,
            "has_sufficient_history": total_analyzed >= 5
        }
