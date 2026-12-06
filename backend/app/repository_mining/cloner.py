import logging
import os
import re
import shutil
import stat
import subprocess
import time
from pathlib import Path
from typing import Optional
from git import Repo
from app.config import settings

logger = logging.getLogger(__name__)

# Strict canonical GitHub HTTPS URL pattern: https://github.com/owner/repo(.git)?(/)?
GITHUB_URL_REGEX = re.compile(
    r"^https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)/([A-Za-z0-9._-]+?)(?:\.git)?/?$"
)


class SafeAnalysisError(Exception):
    """Exception carrying a safe, user-facing error message without internal paths or tracebacks."""


class AnalysisTimeoutError(SafeAnalysisError):
    """Raised when repository acquisition or analysis exceeds ANALYSIS_TIMEOUT_SECONDS."""


def _handle_remove_readonly(func, path, exc_info):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        pass


def force_remove_tree(path: Path | str) -> None:
    """Recursively deletes a directory tree, clearing Windows read-only attributes (e.g. .git pack files)."""
    target = Path(path)
    if target.exists():
        shutil.rmtree(target, onerror=_handle_remove_readonly)


def check_deadline(deadline: Optional[float]) -> None:
    if deadline is not None and time.monotonic() > deadline:
        raise AnalysisTimeoutError(
            f"Analysis timed out after exceeding the {settings.ANALYSIS_TIMEOUT_SECONDS}s limit."
        )


def _measure_repo_footprint(repo_dir: Path) -> tuple[int, int]:
    """Returns (total_bytes, total_files) excluding .git and skipping symlinks."""
    total_bytes = 0
    total_files = 0
    root_resolved = repo_dir.resolve()

    for root, dirs, files in os.walk(repo_dir, followlinks=False):
        dirs[:] = [
            d for d in dirs
            if d != ".git" and not os.path.islink(os.path.join(root, d))
        ]
        for fname in files:
            fpath = Path(root) / fname
            if fpath.is_symlink():
                continue
            try:
                resolved = fpath.resolve()
                if not resolved.is_relative_to(root_resolved):
                    continue
                total_bytes += fpath.stat().st_size
                total_files += 1
            except OSError:
                continue

    return total_bytes, total_files


class RepositoryCloner:
    """Clones and validates public GitHub repositories."""

    @staticmethod
    def parse_repo_identifier(url: str) -> tuple[str, str, bool]:
        """
        Validates a canonical https://github.com/owner/repo URL.
        Returns normalized lowercase (owner, name, False).
        Local folder paths and non-GitHub URLs are rejected.
        """
        if not isinstance(url, str):
            raise ValueError("Repository URL must be a string.")
        clean = url.strip()
        match = GITHUB_URL_REGEX.match(clean)
        if not match:
            raise ValueError(
                "Invalid repository URL. Only public https://github.com/owner/repo URLs are accepted."
            )

        owner = match.group(1).lower()
        name = match.group(2).lower()
        if name in (".", "..") or ".." in name:
            raise ValueError(
                "Invalid repository URL. Repository name contains disallowed path segments."
            )

        return (owner, name, False)

    @classmethod
    def normalize_github_url(cls, url: str) -> tuple[str, str, str]:
        """Returns (canonical_url, owner, name) with lowercase owner/name."""
        owner, name, _ = cls.parse_repo_identifier(url)
        canonical_url = f"https://github.com/{owner}/{name}"
        return canonical_url, owner, name

    @classmethod
    def _validate_footprint(cls, repo_dir: Path) -> None:
        max_bytes = settings.MAX_REPO_SIZE_MB * 1024 * 1024
        max_files = settings.MAX_FILES_TO_SCAN * 2
        total_bytes, total_files = _measure_repo_footprint(repo_dir)
        if total_bytes > max_bytes:
            force_remove_tree(repo_dir)
            raise SafeAnalysisError(
                f"Repository exceeds the maximum allowed size of {settings.MAX_REPO_SIZE_MB} MB."
            )
        if total_files > max_files:
            force_remove_tree(repo_dir)
            raise SafeAnalysisError(
                f"Repository exceeds the maximum allowed file limit ({max_files} files)."
            )

    @staticmethod
    def get_head_sha(repo_path: str) -> str:
        """Returns the full 40-char HEAD commit SHA for a cloned repository."""
        repo = Repo(repo_path)
        return repo.head.commit.hexsha

    @classmethod
    def _resolve_remote_default_branch(cls, dest_dir_str: str, clone_env: dict[str, str], timeout: float) -> str:
        """Determines the remote default branch name for an existing clone."""
        # Try refreshing origin/HEAD from remote
        subprocess.run(
            ["git", "-C", dest_dir_str, "remote", "set-head", "origin", "--auto"],
            env=clone_env,
            timeout=timeout,
            capture_output=True,
            text=True,
            check=False,
        )
        sym = subprocess.run(
            ["git", "-C", dest_dir_str, "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
            env=clone_env,
            timeout=timeout,
            capture_output=True,
            text=True,
            check=False,
        )
        if sym.returncode == 0 and sym.stdout.strip():
            ref = sym.stdout.strip()
            if ref.startswith("origin/"):
                return ref[len("origin/"):]
            return ref

        # Fallback: inspect current local branch if matching remote branch exists
        repo = Repo(dest_dir_str)
        if not repo.head.is_detached:
            active = repo.active_branch.name
            check_ref = subprocess.run(
                ["git", "-C", dest_dir_str, "show-ref", "--verify", f"refs/remotes/origin/{active}"],
                env=clone_env,
                timeout=timeout,
                capture_output=True,
                text=True,
                check=False,
            )
            if check_ref.returncode == 0:
                return active

        for candidate in ("main", "master"):
            check_ref = subprocess.run(
                ["git", "-C", dest_dir_str, "show-ref", "--verify", f"refs/remotes/origin/{candidate}"],
                env=clone_env,
                timeout=timeout,
                capture_output=True,
                text=True,
                check=False,
            )
            if check_ref.returncode == 0:
                return candidate

        raise RuntimeError("Unable to determine remote default branch.")

    @classmethod
    def _refresh_cached_repo(
        cls,
        dest_dir: Path,
        canonical_url: str,
        clone_env: dict[str, str],
        remaining: float,
    ) -> str:
        """
        Fetches latest commits up to CLONE_DEPTH and resets to the remote default branch.
        Returns the resolved default branch name.
        """
        dest_dir_str = str(dest_dir)
        # Ensure origin points to the canonical URL
        subprocess.run(
            ["git", "-C", dest_dir_str, "remote", "set-url", "origin", canonical_url],
            env=clone_env,
            timeout=remaining,
            capture_output=True,
            text=True,
            check=True,
        )
        subprocess.run(
            [
                "git",
                "-C",
                dest_dir_str,
                "fetch",
                "--depth",
                str(settings.CLONE_DEPTH),
                "origin",
            ],
            env=clone_env,
            timeout=remaining,
            capture_output=True,
            text=True,
            check=True,
        )
        branch = cls._resolve_remote_default_branch(dest_dir_str, clone_env, remaining)
        subprocess.run(
            ["git", "-C", dest_dir_str, "checkout", "-B", branch, f"origin/{branch}"],
            env=clone_env,
            timeout=remaining,
            capture_output=True,
            text=True,
            check=True,
        )
        subprocess.run(
            ["git", "-C", dest_dir_str, "reset", "--hard", f"origin/{branch}"],
            env=clone_env,
            timeout=remaining,
            capture_output=True,
            text=True,
            check=True,
        )
        subprocess.run(
            ["git", "-C", dest_dir_str, "clean", "-fd"],
            env=clone_env,
            timeout=remaining,
            capture_output=True,
            text=True,
            check=True,
        )
        return branch

    @classmethod
    def acquire_repository(
        cls,
        url: str,
        progress_callback=None,
        deadline: Optional[float] = None,
    ) -> tuple[str, str, str, str]:
        """
        Clones or updates a cached public GitHub repository and returns
        (local_path, owner, name, default_branch).
        """
        check_deadline(deadline)
        canonical_url, owner, name = cls.normalize_github_url(url)

        storage_root = Path(settings.REPOS_STORAGE_DIR).resolve()
        dest_dir = (storage_root / f"{owner}_{name}").resolve()
        if not dest_dir.is_relative_to(storage_root):
            raise SafeAnalysisError("Invalid repository storage destination.")

        dest_dir_str = str(dest_dir)
        clone_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        remaining = (
            max(5.0, deadline - time.monotonic())
            if deadline is not None
            else float(settings.ANALYSIS_TIMEOUT_SECONDS)
        )

        if dest_dir.exists() and (dest_dir / ".git").exists():
            if progress_callback:
                progress_callback("Fetching latest commits from remote", 10.0)
            try:
                branch = cls._refresh_cached_repo(dest_dir, canonical_url, clone_env, remaining)
                check_deadline(deadline)
                cls._validate_footprint(dest_dir)
                return (dest_dir_str, owner, name, branch)
            except SafeAnalysisError:
                raise
            except subprocess.TimeoutExpired:
                force_remove_tree(dest_dir_str)
                logger.warning("Git fetch timed out for %s/%s after %.1fs", owner, name, remaining)
                raise AnalysisTimeoutError(
                    f"Repository fetch timed out after exceeding the {settings.ANALYSIS_TIMEOUT_SECONDS}s limit."
                )
            except Exception as exc:
                logger.warning(
                    "Refresh failed for cached repository %s/%s (%s); re-cloning",
                    owner,
                    name,
                    type(exc).__name__,
                )
                force_remove_tree(dest_dir_str)

        if dest_dir.exists() and not (dest_dir / ".git").exists():
            force_remove_tree(dest_dir_str)

        if progress_callback:
            progress_callback("Cloning repository", 10.0)

        dest_dir.parent.mkdir(parents=True, exist_ok=True)
        remaining = (
            max(5.0, deadline - time.monotonic())
            if deadline is not None
            else float(settings.ANALYSIS_TIMEOUT_SECONDS)
        )

        cmd = [
            "git",
            "clone",
            "--depth",
            str(settings.CLONE_DEPTH),
            "--single-branch",
            "--",
            canonical_url,
            dest_dir_str,
        ]

        try:
            subprocess.run(
                cmd,
                env=clone_env,
                timeout=remaining,
                capture_output=True,
                text=True,
                check=True,
            )
            check_deadline(deadline)
            cls._validate_footprint(dest_dir)
            repo = Repo(dest_dir_str)
            branch = repo.active_branch.name if not repo.head.is_detached else "main"
            return (dest_dir_str, owner, name, branch)
        except SafeAnalysisError:
            raise
        except subprocess.TimeoutExpired:
            force_remove_tree(dest_dir_str)
            logger.warning("Git clone timed out for %s/%s after %.1fs", owner, name, remaining)
            raise AnalysisTimeoutError(
                f"Repository clone timed out after exceeding the {settings.ANALYSIS_TIMEOUT_SECONDS}s limit."
            )
        except subprocess.CalledProcessError as exc:
            force_remove_tree(dest_dir_str)
            logger.error("Git clone failed for %s/%s (exit=%s): %s", owner, name, exc.returncode, (exc.stderr or "").strip())
            raise SafeAnalysisError(
                "Unable to clone repository. Please verify the URL is a valid, public GitHub repository."
            )
        except Exception:
            force_remove_tree(dest_dir_str)
            logger.exception("Unexpected clone error for %s/%s", owner, name)
            raise SafeAnalysisError("Repository acquisition failed unexpectedly.")
