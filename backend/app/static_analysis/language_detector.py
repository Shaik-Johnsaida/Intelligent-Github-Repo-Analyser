import os
from collections import defaultdict
from pathlib import Path
from typing import Optional
from app.config import settings
from app.repository_mining.cloner import check_deadline

SOURCE_CODE_EXTENSIONS = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
    ".c": "C",
    ".cpp": "C++",
    ".h": "C/C++ Header",
    ".cs": "C#",
}

NON_CODE_EXTENSIONS = {
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".md": "Markdown",
    ".sql": "SQL",
    ".sh": "Shell",
}

ALL_RECOGNIZED_EXTENSIONS = {**SOURCE_CODE_EXTENSIONS, **NON_CODE_EXTENSIONS}

IGNORE_DIRS = {
    ".git", "node_modules", "venv", ".venv", "env", "__pycache__",
    "dist", "build", ".next", ".nuxt", "target", "vendor", ".idea", ".vscode",
    "coverage", ".pytest_cache",
}

IGNORE_FILENAMES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "cargo.lock",
}


def _inspect_file(filepath: Path, base_path: Path, root_resolved: Path, max_file_bytes: int) -> Optional[dict]:
    ext = filepath.suffix.lower()
    if ext not in ALL_RECOGNIZED_EXTENSIONS or filepath.is_symlink():
        return None
    try:
        resolved = filepath.resolve()
        if not resolved.is_relative_to(root_resolved) or filepath.stat().st_size > max_file_bytes:
            return None
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            lines = sum(1 for line in f if line.strip())
    except OSError:
        return None

    return {
        "path": str(filepath.relative_to(base_path)).replace("\\", "/"),
        "language": ALL_RECOGNIZED_EXTENSIONS[ext],
        "loc": lines,
        "is_source_code": ext in SOURCE_CODE_EXTENSIONS,
    }


def _compute_language_breakdown(source_files: list[dict], source_loc: int) -> tuple[dict, str]:
    source_percentages: dict[str, float] = {}
    if source_loc > 0:
        for item in source_files:
            lang = item["language"]
            source_percentages[lang] = source_percentages.get(lang, 0) + item["loc"]
        for lang, loc in source_percentages.items():
            source_percentages[lang] = round((loc / source_loc) * 100, 1)
    primary = max(source_percentages, key=source_percentages.get) if source_percentages else "Unknown"
    return source_percentages, primary


class LanguageDetector:
    """Scans repository files, strictly separating executable source code from documentation and assets."""

    @staticmethod
    def is_source_code(path: str) -> bool:
        return Path(path).suffix.lower() in SOURCE_CODE_EXTENSIONS

    @staticmethod
    def analyze(repo_path: str, deadline: Optional[float] = None) -> dict:
        p = Path(repo_path)
        root_resolved = p.resolve()
        lang_files: dict[str, int] = defaultdict(int)
        file_list: list[dict] = []
        source_files: list[dict] = []
        non_code_files: list[dict] = []
        total_loc = 0
        source_loc = 0
        max_files = settings.MAX_FILES_TO_SCAN
        max_file_bytes = settings.MAX_FILE_SIZE_BYTES
        truncated = False

        for root, dirs, files in os.walk(repo_path, followlinks=False):
            check_deadline(deadline)
            dirs[:] = [
                d for d in dirs
                if d not in IGNORE_DIRS and not d.startswith(".") and not os.path.islink(os.path.join(root, d))
            ]
            for file in files:
                if len(file_list) >= max_files:
                    truncated = True
                    break
                if file in IGNORE_FILENAMES:
                    continue
                item = _inspect_file(Path(root) / file, p, root_resolved, max_file_bytes)
                if item is None:
                    continue
                lang_files[item["language"]] += 1
                total_loc += item["loc"]
                file_list.append(item)
                if item["is_source_code"]:
                    source_files.append(item)
                    source_loc += item["loc"]
                else:
                    non_code_files.append(item)
            if truncated:
                break

        source_percentages, primary_language = _compute_language_breakdown(source_files, source_loc)
        return {
            "total_files": len(file_list),
            "source_files_count": len(source_files),
            "non_code_files_count": len(non_code_files),
            "total_loc": total_loc,
            "source_loc": source_loc,
            "primary_language": primary_language,
            "language_percentages": source_percentages,
            "language_files": dict(lang_files),
            "files": file_list,
            "source_files": source_files,
            "non_code_files": non_code_files,
            "scan_truncated": truncated,
        }
