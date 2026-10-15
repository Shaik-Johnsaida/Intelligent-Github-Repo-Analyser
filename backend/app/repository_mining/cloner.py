import os
import re
import shutil
from pathlib import Path
from git import Repo, GitCommandError
from app.config import settings

class RepositoryCloner:
    """Clones or resolves a target repository from a GitHub URL or local path."""

    @staticmethod
    def parse_repo_identifier(url_or_path: str) -> tuple[str, str, bool]:
        """Returns (owner, name, is_local)."""
        clean = url_or_path.strip().rstrip("/")
        # Check if local path exists
        if os.path.exists(clean) and os.path.isdir(clean):
            p = Path(clean)
            return ("local", p.name, True)
        
        # GitHub pattern: https://github.com/owner/repo or git@github.com:owner/repo
        match = re.search(r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?$", clean)
        if match:
            return (match.group(1), match.group(2), False)
        
        # Generic git URL or owner/name format
        parts = clean.split("/")
        if len(parts) >= 2:
            return (parts[-2], parts[-1].replace(".git", ""), False)
        
        raise ValueError(f"Invalid repository specification: '{url_or_path}'. Must be a valid GitHub URL or local path.")

    @staticmethod
    def acquire_repository(url_or_path: str, progress_callback=None) -> tuple[str, str, str, str]:
        """
        Acquires repository and returns (local_path, owner, name, default_branch).
        Uses shallow/full clone into settings.REPOS_STORAGE_DIR.
        """
        owner, name, is_local = RepositoryCloner.parse_repo_identifier(url_or_path)
        dest_dir = Path(settings.REPOS_STORAGE_DIR) / f"{owner}_{name}"

        if is_local:
            if progress_callback:
                progress_callback("Reading local repository", 10.0)
            repo = Repo(url_or_path)
            branch = repo.active_branch.name if not repo.head.is_detached else "main"
            return (str(Path(url_or_path).resolve()), owner, name, branch)

        dest_dir_str = str(dest_dir.resolve())
        if dest_dir.exists() and (dest_dir / ".git").exists():
            if progress_callback:
                progress_callback("Using cached repository", 10.0)
            try:
                repo = Repo(dest_dir_str)
                branch = repo.active_branch.name if not repo.head.is_detached else "main"
                return (dest_dir_str, owner, name, branch)
            except Exception:
                shutil.rmtree(dest_dir_str, ignore_errors=True)

        if progress_callback:
            progress_callback("Cloning repository", 10.0)

        # Clone repository
        dest_dir.parent.mkdir(parents=True, exist_ok=True)
        try:
            repo = Repo.clone_from(
                url_or_path,
                dest_dir_str,
                depth=settings.MAX_COMMITS_TO_ANALYZE,
                no_single_branch=False
            )
            branch = repo.active_branch.name if not repo.head.is_detached else "main"
            return (dest_dir_str, owner, name, branch)
        except GitCommandError as e:
            raise RuntimeError(f"Git clone failed: {e.stderr or str(e)}")
