import subprocess
from pathlib import Path
from typing import Optional
from app.schemas.comparison import GitCommitItem, GitRangeSummary


def _unavailable_range(from_sha: str, to_sha: str, note: str, git_available: bool = False) -> GitRangeSummary:
    return GitRangeSummary(
        git_available=git_available,
        from_sha=from_sha,
        to_sha=to_sha,
        commit_count=0,
        authors_count=0,
        author_names=[],
        files_changed_count=0,
        commits=[],
        note=note,
    )


def _run_git(repo_path: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", repo_path, *args],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


def build_git_range(repo_path: Optional[str], from_sha: str, to_sha: str) -> GitRangeSummary:
    if from_sha == to_sha:
        return _unavailable_range(from_sha, to_sha, "Both snapshots point to the same commit SHA.", git_available=True)

    if not repo_path or not (Path(repo_path) / ".git").exists():
        return _unavailable_range(from_sha, to_sha, "Local git clone is unavailable; showing snapshot-only comparison.")

    if _run_git(repo_path, ["cat-file", "-e", f"{from_sha}^{{commit}}"]).returncode != 0 or _run_git(repo_path, ["cat-file", "-e", f"{to_sha}^{{commit}}"]).returncode != 0:
        return _unavailable_range(
            from_sha, to_sha,
            "Previous commit could not be reached in local git history (force-push or outside fetch depth); showing snapshot-only comparison.",
        )

    if _run_git(repo_path, ["merge-base", "--is-ancestor", from_sha, to_sha]).returncode != 0:
        return _unavailable_range(
            from_sha, to_sha,
            "Commit history diverged (force-push or rebase detected); showing snapshot-only comparison.",
        )

    log_proc = _run_git(repo_path, ["log", "--format=%h%x1f%an%x1f%cI%x1f%s", f"{from_sha}..{to_sha}"])
    if log_proc.returncode != 0:
        return _unavailable_range(from_sha, to_sha, "Unable to read commit range from local git repository; showing snapshot-only comparison.")

    commits: list[GitCommitItem] = []
    author_names_set: set[str] = set()
    lines = list(filter(None, map(str.strip, log_proc.stdout.splitlines())))
    for ln in lines:
        parts = ln.split("\x1f", 3)
        if len(parts) < 4:
            continue
        short_sha, author_name, committed_at, subject = parts
        clean_name = author_name.strip()
        clean_name = "Contributor" if not clean_name or "@" in clean_name else clean_name
        author_names_set.add(clean_name)
        if len(commits) < 10:
            commits.append(GitCommitItem(
                short_sha=short_sha.strip(),
                subject=subject.strip(),
                author_name=clean_name,
                committed_at=committed_at.strip(),
            ))

    diff_proc = _run_git(repo_path, ["diff", "--name-only", f"{from_sha}..{to_sha}"])
    files_changed = len(list(filter(None, map(str.strip, diff_proc.stdout.splitlines())))) if diff_proc.returncode == 0 else 0

    return GitRangeSummary(
        git_available=True,
        from_sha=from_sha,
        to_sha=to_sha,
        commit_count=len(lines),
        authors_count=len(author_names_set),
        author_names=sorted(author_names_set),
        files_changed_count=files_changed,
        commits=commits,
    )
