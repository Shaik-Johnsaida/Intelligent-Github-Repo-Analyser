import os
from pathlib import Path
from collections import defaultdict

LANGUAGE_EXTENSIONS = {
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

IGNORE_DIRS = {
    ".git", "node_modules", "venv", ".venv", "env", "__pycache__",
    "dist", "build", ".next", ".nuxt", "target", "vendor", ".idea", ".vscode"
}

class LanguageDetector:
    """Scans repository files and calculates language distribution and LOC."""

    @staticmethod
    def analyze(repo_path: str) -> dict:
        p = Path(repo_path)
        lang_loc = defaultdict(int)
        lang_files = defaultdict(int)
        file_list = []
        total_loc = 0

        for root, dirs, files in os.walk(repo_path):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]

            for file in files:
                filepath = Path(root) / file
                rel_path = str(filepath.relative_to(p)).replace("\\", "/")
                ext = filepath.suffix.lower()

                if ext in LANGUAGE_EXTENSIONS:
                    lang = LANGUAGE_EXTENSIONS[ext]
                    try:
                        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                            lines = sum(1 for line in f if line.strip())
                    except Exception:
                        lines = 0

                    lang_loc[lang] += lines
                    lang_files[lang] += 1
                    total_loc += lines
                    file_list.append({
                        "path": rel_path,
                        "language": lang,
                        "loc": lines
                    })

        total_files = len(file_list)
        lang_percentages = {}
        if total_loc > 0:
            for lang, loc in lang_loc.items():
                lang_percentages[lang] = round((loc / total_loc) * 100, 1)

        primary_language = max(lang_percentages, key=lang_percentages.get) if lang_percentages else "Unknown"

        return {
            "total_files": total_files,
            "total_loc": total_loc,
            "primary_language": primary_language,
            "language_percentages": lang_percentages,
            "language_files": dict(lang_files),
            "language_loc": dict(lang_loc),
            "files": file_list
        }
