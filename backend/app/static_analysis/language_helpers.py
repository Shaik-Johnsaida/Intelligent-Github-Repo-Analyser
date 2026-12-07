from pathlib import Path
from typing import Optional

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


def inspect_file_entry(filepath: Path, base_path: Path, root_resolved: Path, max_file_bytes: int) -> Optional[dict]:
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


def compute_language_breakdown(source_files: list[dict], source_loc: int) -> tuple[dict, str]:
    source_percentages: dict[str, float] = {}
    if source_loc > 0:
        totals: dict[str, int] = {}
        for item in source_files:
            totals[item["language"]] = totals.get(item["language"], 0) + item["loc"]
        source_percentages = {lang: round((loc / source_loc) * 100, 1) for lang, loc in totals.items()}
    primary = max(source_percentages, key=source_percentages.get) if source_percentages else "Unknown"
    return source_percentages, primary
