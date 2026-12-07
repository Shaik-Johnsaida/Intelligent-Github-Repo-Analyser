import logging
import subprocess
import time
from collections import defaultdict
from typing import Optional

from app.config import settings
from app.repository_mining.cloner import AnalysisTimeoutError, check_deadline
from app.repository_mining.git_miner_helpers import (
    DEFECT_REGEX,
    ISSUE_TRACKER_REGEX,
    MAX_CO_CHANGE_FILES_PER_COMMIT,
    REFACTOR_REGEX,
    hash_author_identifier,
    normalize_iso_timestamp,
    parse_numstat_lines,
    record_co_changes,
    resolve_author_identity,
)

logger = logging.getLogger(__name__)
__all__ = [
    "DEFECT_REGEX",
    "ISSUE_TRACKER_REGEX",
    "REFACTOR_REGEX",
    "MAX_CO_CHANGE_FILES_PER_COMMIT",
    "hash_author_identifier",
    "GitHistoryMiner",
]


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

            for record in self._run_git_log(deadline).split("\x1e"):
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
                    verified_issue_fixes += int(has_issue_ref)
                    heuristic_fixes += int(not has_issue_ref)
                if is_refactor:
                    refactor_commits.append(commit_hash)

                author_hash, author_name = resolve_author_identity(raw_name, raw_email)
                author_stats[author_hash]["name"] = author_name
                author_stats[author_hash]["contributor_id"] = author_hash
                author_stats[author_hash]["commits"] += 1

                insertions, deletions, changed_files = parse_numstat_lines(
                    numstat_body, is_defect_fix, author_hash, file_churn, author_file_mods
                )
                author_stats[author_hash]["added"] += insertions
                author_stats[author_hash]["deleted"] += deletions
                record_co_changes(changed_files, co_change_counts)

                total_analyzed += 1
                commits_data.append({
                    "hash": commit_hash,
                    "author_name": author_name,
                    "author_hash": author_hash,
                    "datetime": normalize_iso_timestamp(committer_iso),
                    "message": msg,
                    "insertions": insertions,
                    "deletions": deletions,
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
                "validation_note": "Identified from commit messages using strict word boundaries and issue tracker identifiers (#123, GH-45). Defect fixes represent maintenance activity and issue closure rather than intrinsic flaw proof.",
            },
        }
