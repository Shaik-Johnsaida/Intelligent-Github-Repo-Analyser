import logging
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Optional
from git import Repo
from app.config import settings
from app.repository_mining.cloner_acquire import execute_shallow_clone, try_refresh_existing
from app.repository_mining.cloner_ops import force_remove_tree, measure_repo_footprint

logger = logging.getLogger(__name__)

# Strict canonical GitHub HTTPS URL pattern: https://github.com/owner/repo(.git)?(/)?
GITHUB_URL_REGEX = re.compile(
    r"^https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)/([A-Za-z0-9._-]+?)(?:\.git)?/?$"
)


class SafeAnalysisError(Exception):
    """Exception carrying a safe, user-facing error message without internal paths or tracebacks."""


class AnalysisTimeoutError(SafeAnalysisError):
    """Raised when repository acquisition or analysis exceeds ANALYSIS_TIMEOUT_SECONDS."""


def check_deadline(deadline: Optional[float]) -> None:
    if deadline is not None and time.monotonic() > deadline:
        raise AnalysisTimeoutError(
            f"Analysis timed out after exceeding the {settings.ANALYSIS_TIMEOUT_SECONDS}s limit."
        )


class RepositoryCloner:
    """Clones and validates public GitHub repositories."""

    @staticmethod
    def parse_repo_identifier(url: str) -> tuple[str, str, bool]:
        if not isinstance(url, str):
            raise ValueError("Repository URL must be a string.")
        match = GITHUB_URL_REGEX.match(url.strip())
        if not match:
            raise ValueError(
                "Invalid repository URL. Only public https://github.com/owner/repo URLs are accepted."
            )
        owner = match.group(1).lower()
        name = match.group(2).lower()
        if name in (".", "..") or ".." in name:
            raise ValueError("Invalid repository name.")
        return owner, name, False

    @classmethod
    def normalize_github_url(cls, url: str) -> tuple[str, str, str]:
        owner, name, _ = cls.parse_repo_identifier(url)
        return f"https://github.com/{owner}/{name}", owner, name

    @staticmethod
    def _validate_footprint(repo_dir: Path) -> None:
        max_bytes = settings.MAX_REPO_SIZE_MB * 1024 * 1024
        max_files = settings.MAX_FILES_TO_SCAN * 2
        total_bytes, total_files = measure_repo_footprint(repo_dir)
        if total_bytes > max_bytes:
            force_remove_tree(repo_dir)
            raise SafeAnalysisError(f"Repository exceeds the maximum allowed size of {settings.MAX_REPO_SIZE_MB} MB.")
        if total_files > max_files:
            force_remove_tree(repo_dir)
            raise SafeAnalysisError(f"Repository exceeds the maximum allowed file limit ({max_files} files).")

    @staticmethod
    def get_head_sha(repo_path: str) -> str:
        """Returns the full 40-char HEAD commit SHA for a cloned repository."""
        return Repo(repo_path).head.commit.hexsha

    @classmethod
    def acquire_repository(
        cls,
        url: str,
        progress_callback=None,
        deadline: Optional[float] = None,
    ) -> tuple[str, str, str, str]:
        check_deadline(deadline)
        canonical_url, owner, name = cls.normalize_github_url(url)
        storage_root = Path(settings.REPOS_STORAGE_DIR).resolve()
        dest_dir = (storage_root / f"{owner}_{name}").resolve()
        if not dest_dir.is_relative_to(storage_root):
            raise SafeAnalysisError("Invalid repository storage destination.")

        dest_dir_str = str(dest_dir)
        clone_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        remaining = max(5.0, deadline - time.monotonic()) if deadline is not None else float(settings.ANALYSIS_TIMEOUT_SECONDS)

        refreshed = try_refresh_existing(
            subprocess.run, dest_dir, canonical_url, owner, name, remaining, clone_env,
            AnalysisTimeoutError, SafeAnalysisError, cls._validate_footprint, check_deadline, deadline, progress_callback,
        )
        if refreshed is not None:
            return refreshed

        if dest_dir.exists():
            force_remove_tree(dest_dir_str)
        if progress_callback:
            progress_callback("Cloning repository", 10.0)
        dest_dir.parent.mkdir(parents=True, exist_ok=True)
        return execute_shallow_clone(
            subprocess.run, canonical_url, dest_dir_str, owner, name, remaining, clone_env,
            AnalysisTimeoutError, SafeAnalysisError, cls._validate_footprint, check_deadline, deadline, logger,
        )
