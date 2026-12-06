import hashlib
import logging
import re
import subprocess
import time
from collections import defaultdict
from typing import Optional
from app.config import settings
from app.repository_mining.cloner import AnalysisTimeoutError, check_deadline

logger = logging.getLogger(__name__)

MAX_CO_CHANGE_FILES_PER_COMMIT = 50

# Strict word-boundary patterns to prevent false positives (e.g. "prefix", "fixtures", "postfix")
DEFECT_REGEX = re.compile(
    r"\b(fix|fixed|fixes|bug|bugs|patch|patched|defect|defects|crash|crashes|fault|faults|regression|resolve|resolved|closes|closed)\b",
    re.IGNORECASE
)
ISSUE_TRACKER_REGEX = re.compile(
    r"(?:fixes\s+#\d+|closes\s+#\d+|resolves\s+#\d+|#\d+|gh-\d+|issue-\d+|[a-zA-Z]{2,}-\d+)",
    re.IGNORECASE
)
REFACTOR_REGEX = re.compile(
    r"\b(refactor|refactoring|cleanup|clean-up|reorganize|restructure|simplify)\b",
    re.IGNORECASE
)


def hash_author_identifier(identifier: str) -> str:
    """Produces a short non-reversible hash for internal author correlation."""
    return hashlib.sha256(identifier.strip().lower().encode("utf-8")).hexdigest()[:12]


class GitHistoryMiner:
    """Mines Git commit history, file churn, co-changes, and defect-fix signals with traceable issue linkage."""

    def __init__(self, repo_path: str, max_commits: int = settings.MAX_COMMITS_TO_ANALYZE):
        self.repo_path = repo_path
        self.max_commits = max_commits

    def _run_git_log(self, deadline: Optional[float]) -> str:
        """Executes a single git log --numstat call instead of per-commit PyDriller traversal."""
        check_deadline(deadline)
        timeout = max(1.0, deadline - time.monotonic()) if deadline is not None else 120.0
        cmd = [
            "git",
            "-c",
            "core.quotePath=false",
            "-C",
            self.repo_path,
            "log",
            "-n",
            str(self.max_commits),
            "--numstat",
            "--no-renames",
            "--format=%x1e%H%x1f%an%x1f%ae%x1f%cI%x1f%B%x1d",
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise AnalysisTimeoutError("Repository analysis exceeded the configured time limit.") from exc

        if proc.returncode != 0:
            stderr_lower = (proc.stderr or "").lower()
            if "does not have any commits" in stderr_lower or "bad default revision" in stderr_lower:
                return ""
            logger.warning("git log failed with exit code %s", proc.returncode)
            return ""
        return proc.stdout

    def mine(self, progress_callback=None, deadline: Optional[float] = None) -> dict:
        commits_data = []
        file_churn = defaultdict(lambda: {"commits": 0, "added": 0, "deleted": 0, "defect_fixes": 0})
        co_change_counts = defaultdict(lambda: defaultdict(int))
        author_file_mods = defaultdict(lambda: defaultdict(int))
        author_stats = defaultdict(lambda: {"commits": 0, "added": 0, "deleted": 0, "name": "", "contributor_id": ""})
        refactor_commits = []
        verified_issue_fixes = 0
        heuristic_fixes = 0

        total_analyzed = 0
        try:
            if progress_callback:
                progress_callback("Mining commit history", 58.0)

            raw_log = self._run_git_log(deadline)
            for record in raw_log.split("\x1e"):
                if not record:
                    continue
                check_deadline(deadline)
                if total_analyzed >= self.max_commits:
                    break

                header, _, numstat_body = record.partition("\x1d")
                parts = header.split("\x1f", 4)
                if len(parts) < 5:
                    continue

                commit_hash, raw_name, raw_email, committer_iso, raw_msg = parts
                commit_hash = commit_hash.strip()
                msg = raw_msg.strip()
                has_issue_ref = bool(ISSUE_TRACKER_REGEX.search(msg))
                is_defect_fix = bool(DEFECT_REGEX.search(msg))
                is_refactor = bool(REFACTOR_REGEX.search(msg))

                if is_defect_fix:
                    if has_issue_ref:
                        verified_issue_fixes += 1
                    else:
                        heuristic_fixes += 1

                if is_refactor:
                    refactor_commits.append(commit_hash)

                email_val = (raw_email or "unknown@local").strip()
                author_hash = hash_author_identifier(email_val)
                name_val = (raw_name or "").strip()
                author_name = name_val if (name_val and "@" not in name_val) else f"Contributor-{author_hash[:6]}"

                author_stats[author_hash]["name"] = author_name
                author_stats[author_hash]["contributor_id"] = author_hash
                author_stats[author_hash]["commits"] += 1

                commit_insertions = 0
                commit_deletions = 0
                changed_files = []
                seen_files = set()

                for line in numstat_body.splitlines():
                    if not line:
                        continue
                    cols = line.split("\t", 2)
                    if len(cols) != 3:
                        continue
                    added_str, deleted_str, path = cols
                    clean_path = path.strip().replace("\\", "/")
                    if not clean_path:
                        continue

                    added = int(added_str) if added_str.isdigit() else 0
                    deleted = int(deleted_str) if deleted_str.isdigit() else 0
                    commit_insertions += added
                    commit_deletions += deleted

                    if clean_path not in seen_files:
                        seen_files.add(clean_path)
                        changed_files.append(clean_path)
                        file_churn[clean_path]["commits"] += 1
                        if is_defect_fix:
                            file_churn[clean_path]["defect_fixes"] += 1
                        author_file_mods[author_hash][clean_path] += 1

                    file_churn[clean_path]["added"] += added
                    file_churn[clean_path]["deleted"] += deleted

                author_stats[author_hash]["added"] += commit_insertions
                author_stats[author_hash]["deleted"] += commit_deletions

                if 2 <= len(changed_files) <= MAX_CO_CHANGE_FILES_PER_COMMIT:
                    for i in range(len(changed_files)):
                        for j in range(i + 1, len(changed_files)):
                            f1, f2 = sorted([changed_files[i], changed_files[j]])
                            co_change_counts[f1][f2] += 1

                iso_raw = committer_iso.strip()
                if iso_raw.endswith("Z"):
                    iso_raw = f"{iso_raw[:-1]}+00:00"

                total_analyzed += 1
                commits_data.append({
                    "hash": commit_hash,
                    "author_name": author_name,
                    "author_hash": author_hash,
                    "datetime": iso_raw,
                    "message": msg,
                    "insertions": commit_insertions,
                    "deletions": commit_deletions,
                    "files_changed": changed_files,
                    "is_defect_fix": is_defect_fix,
                    "has_issue_ref": has_issue_ref,
                    "is_refactor": is_refactor,
                })

                if progress_callback and total_analyzed % 100 == 0:
                    progress_callback(f"Mining commit history ({total_analyzed} commits)", 65.0)

        except AnalysisTimeoutError:
            raise
        except Exception as e:
            logger.warning("Partial git history extraction anomaly: %s", type(e).__name__)

        return {
            "total_commits": total_analyzed,
            "commits": commits_data,
            "file_churn": dict(file_churn),
            "co_change_counts": {k: dict(v) for k, v in co_change_counts.items()},
            "author_stats": dict(author_stats),
            "author_file_mods": {k: dict(v) for k, v in author_file_mods.items()},
            "refactor_commits": refactor_commits,
            "has_sufficient_history": total_analyzed >= 5,
            "defect_classification_summary": {
                "method": "Word-boundary regex with issue tracker ticket linkage",
                "total_defect_commits": verified_issue_fixes + heuristic_fixes,
                "verified_issue_fixes_count": verified_issue_fixes,
                "heuristic_defect_fixes_count": heuristic_fixes,
                "validation_note": "Identified from commit messages using strict word boundaries and issue tracker identifiers (#123, GH-45). Defect fixes represent maintenance activity and issue closure rather than intrinsic flaw proof."
            }
        }
