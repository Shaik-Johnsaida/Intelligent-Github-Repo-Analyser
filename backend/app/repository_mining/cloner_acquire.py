import subprocess
from pathlib import Path
from git import Repo
from app.config import settings
from app.repository_mining.cloner_ops import force_remove_tree, refresh_cached_repo


def try_refresh_existing(
    run_fn,
    dest_dir: Path,
    canonical_url: str,
    owner: str,
    name: str,
    remaining: float,
    clone_env: dict,
    timeout_cls,
    error_cls,
    validate_fn,
    deadline_fn,
    deadline,
    progress_callback,
) -> tuple[str, str, str, str] | None:
    if not (dest_dir.exists() and (dest_dir / ".git").exists()):
        return None
    if progress_callback:
        progress_callback("Fetching latest commits from remote", 10.0)
    try:
        branch = refresh_cached_repo(run_fn, dest_dir, canonical_url, clone_env, remaining)
        deadline_fn(deadline)
        validate_fn(dest_dir)
        return (str(dest_dir), owner, name, branch)
    except error_cls:
        raise
    except subprocess.TimeoutExpired:
        force_remove_tree(str(dest_dir))
        raise timeout_cls(
            f"Repository fetch timed out after exceeding the {settings.ANALYSIS_TIMEOUT_SECONDS}s limit."
        )
    except Exception:
        force_remove_tree(str(dest_dir))
        return None


def execute_shallow_clone(
    run_fn,
    canonical_url: str,
    dest_dir_str: str,
    owner: str,
    name: str,
    remaining: float,
    clone_env: dict,
    timeout_cls,
    error_cls,
    validate_fn,
    deadline_fn,
    deadline,
    logger,
) -> tuple[str, str, str, str]:
    cmd = [
        "git", "clone", "--depth", str(settings.CLONE_DEPTH), "--single-branch", "--", canonical_url, dest_dir_str,
    ]
    try:
        run_fn(cmd, env=clone_env, timeout=remaining, capture_output=True, text=True, check=True)
        deadline_fn(deadline)
        validate_fn(Path(dest_dir_str))
        repo = Repo(dest_dir_str)
        branch = repo.active_branch.name if not repo.head.is_detached else "main"
        return (dest_dir_str, owner, name, branch)
    except error_cls:
        raise
    except subprocess.TimeoutExpired:
        force_remove_tree(dest_dir_str)
        raise timeout_cls(f"Repository clone timed out after exceeding the {settings.ANALYSIS_TIMEOUT_SECONDS}s limit.")
    except subprocess.CalledProcessError as exc:
        force_remove_tree(dest_dir_str)
        logger.error("Git clone failed for %s/%s (exit=%s): %s", owner, name, exc.returncode, (exc.stderr or "").strip())
        raise error_cls("Unable to clone repository. Please verify the URL is a valid, public GitHub repository.")
    except Exception:
        force_remove_tree(dest_dir_str)
        logger.exception("Unexpected clone error for %s/%s", owner, name)
        raise error_cls("Repository acquisition failed unexpectedly.")
