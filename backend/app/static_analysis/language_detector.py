import os
from collections import defaultdict
from pathlib import Path
from typing import Optional
from app.config import settings
from app.repository_mining.cloner import check_deadline

# Extensions considered executable source code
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
    ".cs": "C#"
}

# Supporting artifacts (only for contract and documentation analysis)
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
    "coverage", ".pytest_cache"
}

IGNORE_FILENAMES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "cargo.lock"
}


class LanguageDetector:
    """Scans repository files, strictly separating executable source code from documentation and assets."""

    @staticmethod
    def is_source_code(path: str) -> bool:
        ext = Path(path).suffix.lower()
        return ext in SOURCE_CODE_EXTENSIONS

    @staticmethod
    def analyze(repo_path: str, deadline: Optional[float] = None) -> dict:
        p = Path(repo_path)
        root_resolved = p.resolve()
        lang_loc = defaultdict(int)
        lang_files = defaultdict(int)
        file_list = []
        source_files = []
        non_code_files = []
        total_loc = 0
        source_loc = 0
        max_files = settings.MAX_FILES_TO_SCAN
        max_file_bytes = settings.MAX_FILE_SIZE_BYTES
        truncated = False

        for root, dirs, files in os.walk(repo_path, followlinks=False):
            check_deadline(deadline)
            dirs[:] = [
                d for d in dirs
                if d not in IGNORE_DIRS
                and not d.startswith(".")
                and not os.path.islink(os.path.join(root, d))
            ]

            for file in files:
                if len(file_list) >= max_files:
                    truncated = True
                    break
                if file in IGNORE_FILENAMES:
                    continue

                filepath = Path(root) / file
                if filepath.is_symlink():
                    continue
                try:
                    resolved = filepath.resolve()
                    if not resolved.is_relative_to(root_resolved):
                        continue
                    if filepath.stat().st_size > max_file_bytes:
                        continue
                except OSError:
                    continue

                rel_path = str(filepath.relative_to(p)).replace("\\", "/")
                ext = filepath.suffix.lower()

                if ext in ALL_RECOGNIZED_EXTENSIONS:
                    lang = ALL_RECOGNIZED_EXTENSIONS[ext]
                    try:
                        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                            lines = sum(1 for line in f if line.strip())
                    except Exception:
                        lines = 0

                    is_code = ext in SOURCE_CODE_EXTENSIONS
                    item = {
                        "path": rel_path,
                        "language": lang,
                        "loc": lines,
                        "is_source_code": is_code
                    }

                    lang_loc[lang] += lines
                    lang_files[lang] += 1
                    total_loc += lines
                    file_list.append(item)

                    if is_code:
                        source_files.append(item)
                        source_loc += lines
                    else:
                        non_code_files.append(item)

            if truncated:
                break

        source_percentages = {}
        if source_loc > 0:
            for item in source_files:
                lang = item["language"]
                source_percentages[lang] = source_percentages.get(lang, 0) + item["loc"]
            for lang, loc in source_percentages.items():
                source_percentages[lang] = round((loc / source_loc) * 100, 1)

        primary_language = max(source_percentages, key=source_percentages.get) if source_percentages else "Unknown"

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
