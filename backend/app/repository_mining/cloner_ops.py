import os
import shutil
import stat
from pathlib import Path
from git import Repo
from app.config import settings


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


def measure_repo_footprint(repo_dir: Path) -> tuple[int, int]:
    """Returns (total_bytes, total_files) excluding .git and skipping symlinks."""
    total_bytes = 0
    total_files = 0
    root_resolved = repo_dir.resolve()

    for root, dirs, files in os.walk(repo_dir, followlinks=False):
        dirs[:] = [d for d in dirs if d != ".git" and not os.path.islink(os.path.join(root, d))]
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


def resolve_remote_default_branch(run_fn, dest_dir_str: str, clone_env: dict[str, str], timeout: float) -> str:
    run_fn(
        ["git", "-C", dest_dir_str, "remote", "set-head", "origin", "--auto"],
        env=clone_env, timeout=timeout, capture_output=True, text=True, check=False,
    )
    sym = run_fn(
        ["git", "-C", dest_dir_str, "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        env=clone_env, timeout=timeout, capture_output=True, text=True, check=False,
    )
    if sym.returncode == 0 and sym.stdout.strip():
        ref = sym.stdout.strip()
        return ref[len("origin/"):] if ref.startswith("origin/") else ref

    repo = Repo(dest_dir_str)
    candidates = ([repo.active_branch.name] if not repo.head.is_detached else []) + ["main", "master"]
    for candidate in candidates:
        check_ref = run_fn(
            ["git", "-C", dest_dir_str, "show-ref", "--verify", f"refs/remotes/origin/{candidate}"],
            env=clone_env, timeout=timeout, capture_output=True, text=True, check=False,
        )
        if check_ref.returncode == 0:
            return candidate

    raise RuntimeError("Unable to determine remote default branch.")


def refresh_cached_repo(
    run_fn,
    dest_dir: Path,
    canonical_url: str,
    clone_env: dict[str, str],
    remaining: float,
) -> str:
    dest_dir_str = str(dest_dir)
    run_fn(
        ["git", "-C", dest_dir_str, "remote", "set-url", "origin", canonical_url],
        env=clone_env, timeout=remaining, capture_output=True, text=True, check=True,
    )
    run_fn(
        ["git", "-C", dest_dir_str, "fetch", "--depth", str(settings.CLONE_DEPTH), "origin"],
        env=clone_env, timeout=remaining, capture_output=True, text=True, check=True,
    )
    branch = resolve_remote_default_branch(run_fn, dest_dir_str, clone_env, remaining)
    run_fn(
        ["git", "-C", dest_dir_str, "checkout", "-B", branch, f"origin/{branch}"],
        env=clone_env, timeout=remaining, capture_output=True, text=True, check=True,
    )
    run_fn(
        ["git", "-C", dest_dir_str, "reset", "--hard", f"origin/{branch}"],
        env=clone_env, timeout=remaining, capture_output=True, text=True, check=True,
    )
    run_fn(
        ["git", "-C", dest_dir_str, "clean", "-fd"],
        env=clone_env, timeout=remaining, capture_output=True, text=True, check=True,
    )
    return branch
